# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate, nowdate

from edu_sphere.school_setup.doctype.class_section.class_section import refresh_count
from edu_sphere.utils.calculations import age_on

MIN_AGE = 2


class Student(Document):
	def validate(self):
		self.first_name = (self.first_name or "").strip()
		self.last_name = (self.last_name or "").strip()
		self.student_name = " ".join(p for p in (self.first_name, self.last_name) if p)
		self.validate_dates()
		self.validate_section()
		self.validate_guardians()
		if self.status in ("Left", "Graduated"):
			self.leaving_date = self.leaving_date or nowdate()
		elif self.leaving_date and self.has_value_changed("status"):
			self.leaving_date = None

	def validate_dates(self):
		if getdate(self.date_of_birth) >= getdate(nowdate()):
			frappe.throw(_("Date of Birth must be in the past."))
		if age_on(self.date_of_birth, nowdate()) < MIN_AGE:
			frappe.throw(_("The student must be at least {0} years old.").format(MIN_AGE))
		if self.admission_date and getdate(self.admission_date) < getdate(self.date_of_birth):
			frappe.throw(_("Admission Date cannot be before the Date of Birth."))

	def validate_section(self):
		if not self.class_section:
			return
		section = frappe.db.get_value(
			"Class Section", self.class_section, ["capacity", "is_active"], as_dict=True
		)
		if not section.is_active and self.has_value_changed("class_section"):
			frappe.throw(_("Class Section {0} is not active.").format(self.class_section))
		if (
			self.status == "Active"
			and section.capacity
			and (self.is_new() or self.has_value_changed("class_section"))
		):
			enrolled = frappe.db.count(
				"Student",
				{"class_section": self.class_section, "status": "Active", "name": ("!=", self.name or "")},
			)
			if enrolled >= cint(section.capacity):
				frappe.throw(
					_("Class Section {0} is full ({1} students).").format(
						self.class_section, section.capacity
					)
				)
		if not self.roll_number or (not self.is_new() and self.has_value_changed("class_section")):
			self.roll_number = next_roll_number(self.class_section, self.name)

	def validate_guardians(self):
		seen = set()
		for row in self.guardians:
			if row.guardian in seen:
				frappe.throw(_("Guardian {0} is listed twice.").format(row.guardian))
			seen.add(row.guardian)
		primaries = [g for g in self.guardians if g.is_primary]
		if self.guardians and not primaries:
			self.guardians[0].is_primary = 1
		elif len(primaries) > 1:
			frappe.throw(_("Only one guardian can be the primary contact."))

	def on_update(self):
		before = self.get_doc_before_save()
		refresh_count(self.class_section)
		if before and before.class_section != self.class_section:
			refresh_count(before.class_section)
		if self.user and before and before.student_name != self.student_name:
			frappe.db.set_value(
				"User", self.user, {"first_name": self.first_name, "last_name": self.last_name}
			)

	def after_delete(self):
		refresh_count(self.class_section)

	@frappe.whitelist()
	def create_portal_user(self, email: str):
		frappe.has_permission("Student", "write", self.name, throw=True)
		from edu_sphere.utils.portal import invite_portal_user

		return invite_portal_user(self, "Student", self.student_name, email)

	@frappe.whitelist()
	def get_overview(self):
		from edu_sphere.utils.attendance import term_percent
		from edu_sphere.utils.fees import outstanding_invoices

		invoices = outstanding_invoices(self.name)
		latest = frappe.get_all(
			"Grade Card",
			filters={"student": self.name, "docstatus": 1},
			fields=["name", "exam", "percentage", "overall_grade", "rank", "result"],
			order_by="creation desc",
			limit=1,
		)
		return {
			"attendance_percent": term_percent(self.name),
			"outstanding": sum(i.outstanding_amount for i in invoices),
			"overdue_invoices": sum(1 for i in invoices if i.status == "Overdue"),
			"latest_result": latest[0] if latest else None,
		}


def next_roll_number(class_section: str, exclude: str | None = None) -> int:
	current = frappe.db.sql(
		"select max(roll_number) from `tabStudent` where class_section = %s and name != %s and status = 'Active'",
		(class_section, exclude or ""),
	)[0][0]
	return cint(current) + 1


@frappe.whitelist()
def promote_students(from_section: str, to_section: str, students=None) -> dict:
	"""Move students to a section of the next class (end-of-year promotion)."""
	frappe.has_permission("Student", "write", throw=True)
	if isinstance(students, str):
		students = frappe.parse_json(students)
	students = students or frappe.get_all(
		"Student", filters={"class_section": from_section, "status": "Active"}, pluck="name"
	)
	moved = 0
	for name in students:
		doc = frappe.get_doc("Student", name)
		if doc.class_section != from_section:
			continue
		doc.class_section = to_section
		doc.roll_number = None
		doc.save()
		moved += 1
	return {"moved": moved}
