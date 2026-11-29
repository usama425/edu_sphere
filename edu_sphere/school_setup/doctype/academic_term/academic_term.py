# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class AcademicTerm(Document):
	def validate(self):
		start, end = getdate(self.start_date), getdate(self.end_date)
		if end <= start:
			frappe.throw(_("End Date must be after Start Date."))
		year_start, year_end = frappe.db.get_value(
			"Academic Year", self.academic_year, ["start_date", "end_date"]
		)
		if start < getdate(year_start) or end > getdate(year_end):
			frappe.throw(_("The term must fall within academic year {0}.").format(self.academic_year))
		overlap = frappe.db.get_value(
			"Academic Term",
			{
				"academic_year": self.academic_year,
				"name": ("!=", self.name),
				"start_date": ("<=", end),
				"end_date": (">=", start),
			},
		)
		if overlap:
			frappe.throw(_("Dates overlap with term {0}.").format(overlap))
