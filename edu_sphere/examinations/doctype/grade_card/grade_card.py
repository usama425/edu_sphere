# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from edu_sphere.utils.results import summarise


class GradeCard(Document):
	def validate(self):
		duplicate = frappe.db.get_value(
			"Grade Card",
			{"student": self.student, "exam": self.exam, "docstatus": ("<", 2), "name": ("!=", self.name)},
		)
		if duplicate:
			frappe.throw(
				_("{0} already has a report card for this exam: {1}").format(
					self.student_name or self.student, duplicate
				)
			)
		if not self.subjects:
			frappe.throw(_("A report card needs at least one subject."))
		summarise(self, self.flags.intervals)
