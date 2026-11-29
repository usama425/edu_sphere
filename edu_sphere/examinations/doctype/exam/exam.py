# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_url, getdate, now_datetime

from edu_sphere.utils.results import apply_ranks, build_grade_cards


class Exam(Document):
	def validate(self):
		seen = set()
		start, end = frappe.db.get_value("Academic Term", self.academic_term, ["start_date", "end_date"])
		for row in self.schedule:
			key = (row.school_class, row.subject)
			if key in seen:
				frappe.throw(
					_("Row {0}: {1} for {2} is listed twice.").format(row.idx, row.subject, row.school_class)
				)
			seen.add(key)
			if flt(row.max_marks) <= 0:
				frappe.throw(_("Row {0}: Max Marks must be greater than zero.").format(row.idx))
			if flt(row.pass_marks) > flt(row.max_marks) or flt(row.pass_marks) < 0:
				frappe.throw(_("Row {0}: Pass Marks must be between 0 and Max Marks.").format(row.idx))
			if row.exam_date and not (getdate(start) <= getdate(row.exam_date) <= getdate(end)):
				frappe.msgprint(
					_("Row {0}: the paper date is outside term {1}.").format(row.idx, self.academic_term),
					indicator="orange",
					alert=True,
				)
		self.validate_class_clashes()

	def validate_class_clashes(self):
		"""A class cannot sit two papers at the same time."""
		from edu_sphere.utils.calculations import overlaps

		rows = [r for r in self.schedule if r.exam_date and r.start_time and r.end_time]
		for i, a in enumerate(rows):
			for b in rows[i + 1 :]:
				if (
					a.school_class == b.school_class
					and getdate(a.exam_date) == getdate(b.exam_date)
					and overlaps(a.start_time, a.end_time, b.start_time, b.end_time)
				):
					frappe.throw(
						_("Rows {0} and {1}: {2} has two papers at the same time.").format(
							a.idx, b.idx, a.school_class
						)
					)

	def sections(self) -> list[str]:
		classes = {r.school_class for r in self.schedule}
		return frappe.get_all(
			"Class Section",
			filters={
				"school_class": ("in", list(classes) or [""]),
				"academic_year": self.academic_year,
				"is_active": 1,
			},
			pluck="name",
			order_by="name",
		)

	@frappe.whitelist()
	def create_marks_entries(self):
		"""One draft Marks Entry per section and paper, ready for teachers to fill."""
		self.check_permission("write")
		frappe.has_permission("Marks Entry", "create", throw=True)
		created = 0
		for section in self.sections():
			school_class = frappe.db.get_value("Class Section", section, "school_class")
			for paper in (r for r in self.schedule if r.school_class == school_class):
				if frappe.db.exists(
					"Marks Entry",
					{
						"exam": self.name,
						"class_section": section,
						"subject": paper.subject,
						"docstatus": ("<", 2),
					},
				):
					continue
				entry = frappe.new_doc("Marks Entry")
				entry.update({"exam": self.name, "class_section": section, "subject": paper.subject})
				entry.fill_students()
				entry.flags.ignore_permissions = True
				entry.flags.skip_teacher_check = True
				entry.insert()
				created += 1
		if created and self.status == "Scheduled":
			self.db_set("status", "Marks Entry")
		return created

	@frappe.whitelist()
	def get_progress(self):
		"""Section by subject matrix of marks entry status for the exam dashboard."""
		entries = frappe.get_all(
			"Marks Entry",
			filters={"exam": self.name, "docstatus": ("<", 2)},
			fields=["name", "class_section", "subject", "docstatus", "average_marks", "pass_count"],
		)
		cards = frappe.db.sql(
			"""select class_section, sum(case when docstatus = 1 then 1 else 0 end) as published, count(*) as total
			from `tabGrade Card` where exam = %s and docstatus < 2 group by class_section""",
			self.name,
			as_dict=True,
		)
		return {
			"entries": entries,
			"grade_cards": {c.class_section: c for c in cards},
			"sections": self.sections(),
		}

	@frappe.whitelist()
	def generate_grade_cards(self, class_section: str | None = None):
		self.check_permission("write")
		frappe.has_permission("Grade Card", "create", throw=True)
		totals = {"created": 0, "updated": 0, "skipped": 0}
		for section in [class_section] if class_section else self.sections():
			pending = frappe.db.count(
				"Marks Entry", {"exam": self.name, "class_section": section, "docstatus": 0}
			)
			if pending:
				frappe.msgprint(
					_("{0}: {1} marks entries are still drafts and were not included.").format(
						section, pending
					),
					indicator="orange",
				)
			result = build_grade_cards(self.name, section)
			for k in totals:
				totals[k] += result[k]
		self.db_set(
			"grade_cards_generated", frappe.db.count("Grade Card", {"exam": self.name, "docstatus": ("<", 2)})
		)
		return totals

	@frappe.whitelist()
	def publish_results(self):
		"""Submit every draft report card; guardians can then see them in the portal."""
		self.check_permission("write")
		frappe.has_permission("Grade Card", "submit", throw=True)
		drafts = frappe.get_all("Grade Card", filters={"exam": self.name, "docstatus": 0}, pluck="name")
		if not drafts and not frappe.db.exists("Grade Card", {"exam": self.name, "docstatus": 1}):
			frappe.throw(_("Generate report cards first."))
		for name in drafts:
			frappe.get_doc("Grade Card", name).submit()
		# ranks again over the final set of cards in each section
		for section in self.sections():
			cards = dict(
				frappe.get_all(
					"Grade Card",
					filters={"exam": self.name, "class_section": section, "docstatus": 1},
					fields=["name", "percentage"],
					as_list=True,
				)
			)
			if cards:
				apply_ranks(cards)
		self.db_set({"status": "Results Published", "results_published_on": now_datetime()})
		return len(drafts)

	@frappe.whitelist()
	def email_report_cards(self, class_section: str | None = None):
		self.check_permission("write")
		frappe.has_permission("Grade Card", "email", throw=True)
		from edu_sphere.utils.notify import can_send_email

		if not can_send_email():
			frappe.throw(_("Set up an outgoing Email Account first."))
		frappe.enqueue(
			"edu_sphere.examinations.doctype.exam.exam.send_report_cards",
			exam=self.name,
			class_section=class_section,
			queue="long",
			timeout=3600,
			enqueue_after_commit=True,
		)
		return _("Report cards are being emailed in the background.")


@frappe.whitelist()
def get_grade_card_names(exam: str, class_section: str) -> list[str]:
	"""Submitted report cards of a section in roll-number order, for the bulk PDF download."""
	frappe.has_permission("Grade Card", "read", throw=True)
	return frappe.get_all(
		"Grade Card",
		filters={"exam": exam, "class_section": class_section, "docstatus": 1},
		pluck="name",
		order_by="roll_number asc, student_name asc",
	)


def send_report_cards(exam: str, class_section: str | None = None):
	"""Background job: email each published report card as a PDF to the student's guardians."""
	from edu_sphere.utils.notify import guardian_emails, send_email

	school = frappe.get_cached_doc("School Settings")
	exam_name = frappe.db.get_value("Exam", exam, "exam_name")
	filters = {"exam": exam, "docstatus": 1}
	if class_section:
		filters["class_section"] = class_section
	for card in frappe.get_all("Grade Card", filters=filters, fields=["name", "student", "student_name"]):
		try:
			sent = send_email(
				guardian_emails(card.student),
				_("{0}: report card for {1}").format(exam_name, card.student_name),
				"report_card",
				{
					"student_name": card.student_name,
					"exam_name": exam_name,
					"school_name": school.school_name,
					"portal_link": get_url("/student-results"),
				},
				reference=("Grade Card", card.name),
				attachments=[
					frappe.attach_print(
						"Grade Card",
						card.name,
						print_format="EduSphere Report Card",
						file_name=f"{card.name}.pdf",
					)
				],
			)
			if sent:
				frappe.db.set_value(
					"Grade Card", card.name, "emailed_on", now_datetime(), update_modified=False
				)
				frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"EduSphere: report card email {card.name} failed")
