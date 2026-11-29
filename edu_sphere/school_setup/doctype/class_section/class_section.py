# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class ClassSection(Document):
	def autoname(self):
		self.section = (self.section or "").strip().upper()
		self.name = f"{self.school_class}-{self.section} ({self.academic_year})"

	def validate(self):
		self.section = (self.section or "").strip().upper()
		if (self.capacity or 0) < 0:
			frappe.throw(_("Capacity cannot be negative."))
		if not self.is_new():
			self.student_count = count_students(self.name)
			if self.capacity and self.student_count > self.capacity:
				frappe.msgprint(
					_("{0} students are enrolled, more than the capacity of {1}.").format(
						self.student_count, self.capacity
					),
					indicator="orange",
					alert=True,
				)


def count_students(section: str) -> int:
	return frappe.db.count("Student", {"class_section": section, "status": "Active"})


def refresh_count(section: str | None):
	if section and frappe.db.exists("Class Section", section):
		frappe.db.set_value(
			"Class Section", section, "student_count", count_students(section), update_modified=False
		)


@frappe.whitelist()
def get_section_students(class_section: str) -> list[dict]:
	frappe.has_permission("Class Section", "read", class_section, throw=True)
	return frappe.get_all(
		"Student",
		filters={"class_section": class_section, "status": "Active"},
		fields=["name", "student_name", "roll_number", "gender"],
		order_by="roll_number asc, student_name asc",
	)
