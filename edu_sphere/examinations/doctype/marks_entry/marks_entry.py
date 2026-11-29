# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from edu_sphere.utils.calculations import grade_for, percentage
from edu_sphere.utils.results import check_exam_open, grading_for
from edu_sphere.utils.teaching import check_teacher_access, get_teacher_for_user


class MarksEntry(Document):
	def validate(self):
		paper = self.get_paper()
		self.max_marks, self.pass_marks = paper.max_marks, paper.pass_marks
		self.school_class = frappe.db.get_value("Class Section", self.class_section, "school_class")
		duplicate = frappe.db.get_value(
			"Marks Entry",
			{
				"exam": self.exam,
				"class_section": self.class_section,
				"subject": self.subject,
				"docstatus": ("<", 2),
				"name": ("!=", self.name),
			},
		)
		if duplicate:
			frappe.throw(
				_("Marks for {0} in {1} are already in {2}.").format(
					self.subject, self.class_section, duplicate
				)
			)
		if not self.flags.skip_teacher_check:
			teacher = check_teacher_access(self.class_section, self.subject, _("enter its marks"))
			if teacher:
				self.teacher = teacher
		self.teacher = self.teacher or get_teacher_for_user()
		self.validate_marks()

	def get_paper(self):
		school_class = frappe.db.get_value("Class Section", self.class_section, "school_class")
		paper = frappe.db.get_value(
			"Exam Schedule Item",
			{
				"parent": self.exam,
				"parenttype": "Exam",
				"school_class": school_class,
				"subject": self.subject,
			},
			["max_marks", "pass_marks"],
			as_dict=True,
		)
		if not paper:
			frappe.throw(
				_("{0} has no {1} paper for {2}. Add it to the exam schedule.").format(
					self.exam, self.subject, school_class
				)
			)
		return paper

	def validate_marks(self):
		intervals = grading_for(frappe.get_cached_doc("Exam", self.exam), self.school_class)
		seen, total, passed, counted = set(), 0.0, 0, 0
		for row in self.marks:
			if row.student in seen:
				frappe.throw(
					_("Row {0}: {1} is listed twice.").format(row.idx, row.student_name or row.student)
				)
			seen.add(row.student)
			if row.is_absent:
				row.marks_obtained = 0
				row.grade = "AB"
				continue
			if flt(row.marks_obtained) < 0 or flt(row.marks_obtained) > flt(self.max_marks):
				frappe.throw(
					_("Row {0}: marks must be between 0 and {1}.").format(row.idx, flt(self.max_marks))
				)
			row.grade = (grade_for(percentage(row.marks_obtained, self.max_marks), intervals) or {}).get(
				"grade"
			)
			total += flt(row.marks_obtained)
			counted += 1
			passed += 1 if flt(row.marks_obtained) >= flt(self.pass_marks) else 0
		self.average_marks = flt(total / counted, 2) if counted else 0
		self.pass_count = passed

	def fill_students(self):
		existing = {r.student: r for r in self.marks}
		self.set("marks", [])
		for st in frappe.get_all(
			"Student",
			filters={"class_section": self.class_section, "status": "Active"},
			fields=["name", "student_name", "roll_number"],
			order_by="roll_number asc, student_name asc",
		):
			row = existing.get(st.name)
			self.append(
				"marks",
				{
					"student": st.name,
					"student_name": st.student_name,
					"roll_number": st.roll_number,
					"marks_obtained": row.marks_obtained if row else None,
					"is_absent": row.is_absent if row else 0,
					"remarks": row.remarks if row else None,
				},
			)

	@frappe.whitelist()
	def get_students(self):
		self.fill_students()
		return self.as_dict()

	def before_submit(self):
		check_exam_open(self.exam)
		missing = [
			r.student_name or r.student
			for r in self.marks
			if not r.is_absent and r.marks_obtained in (None, "")
		]
		if missing:
			frappe.throw(_("Enter marks (or tick Absent) for: {0}").format(", ".join(missing[:10])))
		present = [r for r in self.marks if not r.is_absent]
		if present and not any(flt(r.marks_obtained) for r in present):
			frappe.throw(_("Every student has 0 marks. Enter the marks before submitting."))

	def before_cancel(self):
		published = frappe.db.exists(
			"Grade Card", {"exam": self.exam, "class_section": self.class_section, "docstatus": 1}
		)
		if published:
			frappe.throw(
				_("Report cards for {0} are already published. Cancel them before changing marks.").format(
					self.class_section
				)
			)
