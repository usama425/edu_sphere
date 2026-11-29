# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GradingScale(Document):
	def validate(self):
		grades, starts = set(), set()
		for row in self.intervals:
			if not 0 <= flt(row.min_percent) <= 100:
				frappe.throw(_("Row {0}: percentage must be between 0 and 100.").format(row.idx))
			if row.grade in grades:
				frappe.throw(_("Grade {0} is listed twice.").format(row.grade))
			if flt(row.min_percent) in starts:
				frappe.throw(_("Two grades start at {0}%.").format(flt(row.min_percent)))
			grades.add(row.grade)
			starts.add(flt(row.min_percent))
		if 0 not in starts:
			frappe.throw(_("One grade must start at 0% so every score gets a grade."))
		# keep highest grade first
		self.intervals.sort(key=lambda r: flt(r.min_percent), reverse=True)
		for i, row in enumerate(self.intervals, start=1):
			row.idx = i
