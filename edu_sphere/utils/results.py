"""Turning submitted marks into report cards (Grade Cards), with grades, GPA and section ranks."""

import frappe
from frappe import _
from frappe.utils import flt

from edu_sphere.utils.attendance import term_percent
from edu_sphere.utils.calculations import gpa, grade_for, percentage, rank
from edu_sphere.utils.settings import get_grading_intervals, setting, setting_float


def grading_for(exam_doc, school_class) -> list[dict]:
	return get_grading_intervals(exam_doc.grading_scale, school_class)


def section_marks(exam: str, class_section: str) -> dict:
	"""{student: [{subject, max, pass, obtained, absent}]} from submitted Marks Entries."""
	rows = frappe.db.sql(
		"""select me.subject, me.max_marks, me.pass_marks, mr.student, mr.marks_obtained, mr.is_absent, mr.remarks
		from `tabMarks Entry` me
		join `tabMarks Entry Row` mr on mr.parent = me.name and mr.parenttype = 'Marks Entry'
		where me.exam = %s and me.class_section = %s and me.docstatus = 1""",
		(exam, class_section),
		as_dict=True,
	)
	by_student = {}
	for r in rows:
		by_student.setdefault(r.student, []).append(r)
	return by_student


def build_grade_cards(exam: str, class_section: str) -> dict:
	"""Create or refresh draft Grade Cards for every student with marks in this section."""
	exam_doc = frappe.get_doc("Exam", exam)
	school_class = frappe.db.get_value("Class Section", class_section, "school_class")
	intervals = grading_for(exam_doc, school_class)
	marks = section_marks(exam, class_section)
	if not marks:
		return {"created": 0, "updated": 0, "skipped": 0}

	highest = {}
	for rows in marks.values():
		for r in rows:
			highest[r.subject] = max(highest.get(r.subject, 0), flt(r.marks_obtained))

	created = updated = skipped = 0
	cards = {}
	for student, rows in marks.items():
		existing = frappe.db.get_value(
			"Grade Card",
			{"student": student, "exam": exam, "docstatus": ("<", 2)},
			["name", "docstatus"],
			as_dict=True,
		)
		if existing and existing.docstatus == 1:
			skipped += 1
			cards[existing.name] = frappe.db.get_value("Grade Card", existing.name, "percentage")
			continue
		card = frappe.get_doc("Grade Card", existing.name) if existing else frappe.new_doc("Grade Card")
		card.update({"student": student, "exam": exam, "class_section": class_section})
		card.roll_number = frappe.db.get_value("Student", student, "roll_number")
		card.set("subjects", [])
		for r in sorted(rows, key=lambda x: x.subject):
			pct = percentage(r.marks_obtained, r.max_marks)
			interval = grade_for(pct, intervals) or {}
			if r.is_absent:
				result = "Absent"
			elif flt(r.marks_obtained) < flt(r.pass_marks) or interval.get("is_fail"):
				result = "Fail"
			else:
				result = "Pass"
			card.append(
				"subjects",
				{
					"subject": r.subject,
					"max_marks": r.max_marks,
					"marks_obtained": 0 if r.is_absent else r.marks_obtained,
					"percentage": flt(pct, 2),
					"grade": "AB" if r.is_absent else interval.get("grade"),
					"grade_point": None if r.is_absent else interval.get("grade_point"),
					"result": result,
					"class_highest": highest.get(r.subject),
					"remarks": r.remarks,
				},
			)
		card.attendance_percent = term_percent(student, exam_doc.academic_term)
		card.flags.intervals = intervals
		card.flags.ignore_permissions = True
		card.save()
		cards[card.name] = card.percentage
		if existing:
			updated += 1
		else:
			created += 1

	apply_ranks(cards)
	return {"created": created, "updated": updated, "skipped": skipped}


def apply_ranks(cards: dict):
	"""cards: {grade_card_name: percentage}. Ranks are written to drafts and submitted cards alike."""
	dense = str(setting("rank_method", "")).startswith("Dense")
	ranks = rank(cards, dense=dense)
	for name, position in ranks.items():
		frappe.db.set_value(
			"Grade Card", name, {"rank": position, "section_strength": len(cards)}, update_modified=False
		)


def summarise(card, intervals=None):
	"""Totals, overall grade, GPA and pass / fail for a Grade Card document."""
	intervals = (
		intervals
		if intervals is not None
		else get_grading_intervals(
			frappe.db.get_value("Exam", card.exam, "grading_scale"),
			frappe.db.get_value("Class Section", card.class_section, "school_class"),
		)
	)
	card.total_max_marks = sum(flt(s.max_marks) for s in card.subjects)
	card.total_marks = sum(flt(s.marks_obtained) for s in card.subjects)
	card.percentage = flt(percentage(card.total_marks, card.total_max_marks), 2)
	card.overall_grade = (grade_for(card.percentage, intervals) or {}).get("grade")
	card.gpa = gpa([s.grade_point for s in card.subjects if s.result != "Absent"])
	failed = any(s.result in ("Fail", "Absent") for s in card.subjects)
	card.result = "Fail" if failed or card.percentage < setting_float("pass_percent", 40) else "Pass"


def check_exam_open(exam: str):
	if frappe.db.get_value("Exam", exam, "status") == "Results Published":
		frappe.throw(_("Results for this exam are already published."))
