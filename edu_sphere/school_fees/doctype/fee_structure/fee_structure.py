# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class FeeStructure(Document):
	def validate(self):
		seen = set()
		for row in self.components:
			if row.fee_category in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.fee_category))
			seen.add(row.fee_category)
			if flt(row.amount) <= 0:
				frappe.throw(_("Row {0}: amount must be greater than zero.").format(row.idx))
		self.total_amount = sum(flt(r.amount) for r in self.components)
		if self.is_active:
			other = frappe.db.get_value(
				"Fee Structure",
				{
					"school_class": self.school_class,
					"academic_year": self.academic_year,
					"frequency": self.frequency,
					"is_active": 1,
					"name": ("!=", self.name),
				},
			)
			if other:
				frappe.msgprint(
					_(
						"{0} is also active for this class, year and frequency. Students may be billed twice."
					).format(other),
					indicator="orange",
					alert=True,
				)

	@frappe.whitelist()
	def generate_invoices(
		self, period_start=None, posting_date=None, due_date=None, class_sections=None, submit=1
	):
		self.check_permission("read")
		frappe.has_permission("Fee Invoice", "create", throw=True)
		if isinstance(class_sections, str):
			class_sections = frappe.parse_json(class_sections)
		from edu_sphere.utils.fees import create_invoices

		return create_invoices(
			self.name, period_start, posting_date, due_date, class_sections, bool(int(submit or 0))
		)
