# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class AcademicYear(Document):
	def validate(self):
		if getdate(self.end_date) <= getdate(self.start_date):
			frappe.throw(_("End Date must be after Start Date."))
		overlap = frappe.db.get_value(
			"Academic Year",
			{
				"name": ("!=", self.name),
				"start_date": ("<=", self.end_date),
				"end_date": (">=", self.start_date),
			},
		)
		if overlap:
			frappe.throw(_("Dates overlap with academic year {0}.").format(overlap))

	def on_update(self):
		for term in frappe.get_all(
			"Academic Term", filters={"academic_year": self.name}, fields=["name", "start_date", "end_date"]
		):
			if getdate(term.start_date) < getdate(self.start_date) or getdate(term.end_date) > getdate(
				self.end_date
			):
				frappe.msgprint(
					_("Term {0} now falls outside this academic year.").format(term.name),
					indicator="orange",
					alert=True,
				)
