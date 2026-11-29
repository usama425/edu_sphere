# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class SchoolClass(Document):
	def validate(self):
		if self.next_class == self.name:
			frappe.throw(_("A class cannot promote to itself."))
		seen = set()
		for row in self.subjects:
			if row.subject in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.subject))
			seen.add(row.subject)
			if (row.weekly_periods or 0) < 0 or (row.max_marks or 0) < 0:
				frappe.throw(_("Row {0}: values cannot be negative.").format(row.idx))
