# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, get_url, getdate, nowdate

from edu_sphere.admissions.doctype.student_leave_application.student_leave_application import (
	approved_leave_for,
)
from edu_sphere.utils.settings import setting_int
from edu_sphere.utils.teaching import check_teacher_access, is_teacher_only


class AttendanceRegister(Document):
	def validate(self):
		date = getdate(self.attendance_date)
		if date > getdate(nowdate()):
			frappe.throw(_("Attendance cannot be marked for a future date."))
		duplicate = frappe.db.get_value(
			"Attendance Register",
			{
				"class_section": self.class_section,
				"attendance_date": date,
				"docstatus": ("<", 2),
				"name": ("!=", self.name),
			},
		)
		if duplicate:
			frappe.throw(
				_("Attendance for {0} on {1} is already in {2}.").format(
					self.class_section, frappe.format(date, "Date"), duplicate
				)
			)
		self.academic_term = frappe.db.get_value(
			"Academic Term", {"start_date": ("<=", date), "end_date": (">=", date)}, "name"
		)
		check_teacher_access(self.class_section, action=_("mark its attendance"))
		if is_teacher_only():
			limit = setting_int("allow_backdated_attendance_days", 3)
			if date_diff(nowdate(), date) > limit:
				frappe.throw(
					_("Teachers can only mark attendance up to {0} days back. Ask the school admin.").format(
						limit
					)
				)
		self.validate_entries()
		self.set_counts()

	def validate_entries(self):
		seen = set()
		for row in self.entries:
			if row.student in seen:
				frappe.throw(
					_("Row {0}: {1} is listed twice.").format(row.idx, row.student_name or row.student)
				)
			seen.add(row.student)
			section = frappe.db.get_value("Student", row.student, "class_section")
			if section != self.class_section:
				frappe.throw(
					_("Row {0}: {1} is not in {2}.").format(
						row.idx, row.student_name or row.student, self.class_section
					)
				)
			if row.status == "Leave" and not row.leave_application:
				row.leave_application = approved_leave_for(row.student, self.attendance_date)

	def set_counts(self):
		self.present_count = sum(1 for r in self.entries if r.status in ("Present", "Late", "Half Day"))
		self.absent_count = sum(1 for r in self.entries if r.status == "Absent")
		self.leave_count = sum(1 for r in self.entries if r.status == "Leave")

	def before_submit(self):
		if not self.entries:
			frappe.throw(_("Add students before submitting. Use <b>Get Students</b>."))
		self.marked_by = frappe.session.user

	def on_submit(self):
		if setting_int("notify_guardian_on_absence", 1) and self.absent_count:
			frappe.enqueue(
				"edu_sphere.academics.doctype.attendance_register.attendance_register.notify_absentees",
				register=self.name,
				enqueue_after_commit=True,
			)

	@frappe.whitelist()
	def get_students(self):
		"""Fill the register with the section's active students; approved leave is pre-marked."""
		check_teacher_access(self.class_section, action=_("mark its attendance"))
		existing = {r.student: r for r in self.entries}
		students = frappe.get_all(
			"Student",
			filters={"class_section": self.class_section, "status": "Active"},
			fields=["name", "student_name", "roll_number"],
			order_by="roll_number asc, student_name asc",
		)
		self.set("entries", [])
		for st in students:
			row = existing.get(st.name)
			leave = approved_leave_for(st.name, self.attendance_date)
			self.append(
				"entries",
				{
					"student": st.name,
					"student_name": st.student_name,
					"roll_number": st.roll_number,
					"status": row.status if row else ("Leave" if leave else "Present"),
					"remarks": row.remarks if row else None,
					"leave_application": leave,
				},
			)
		self.set_counts()
		return self.as_dict()


def notify_absentees(register: str):
	from edu_sphere.utils.notify import guardian_emails, send_email

	doc = frappe.get_doc("Attendance Register", register)
	school = frappe.get_cached_doc("School Settings")
	for row in doc.entries:
		if row.status != "Absent":
			continue
		send_email(
			guardian_emails(row.student, primary_only=True),
			_("{0} was absent today").format(row.student_name),
			"absence_alert",
			{
				"student_name": row.student_name,
				"date": frappe.format(doc.attendance_date, "Date"),
				"class_section": doc.class_section,
				"school_name": school.school_name,
				"portal_link": get_url("/student-attendance"),
			},
			reference=("Student", row.student),
		)
