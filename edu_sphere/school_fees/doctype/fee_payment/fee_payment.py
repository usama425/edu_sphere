# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from edu_sphere.utils.calculations import allocate_oldest_first
from edu_sphere.utils.fees import outstanding_invoices, refresh_invoice


class FeePayment(Document):
	def validate(self):
		if flt(self.paid_amount) <= 0:
			frappe.throw(_("Amount Received must be greater than zero."))
		if self.mode_of_payment in ("Cheque", "Bank Transfer") and not self.reference_no:
			frappe.throw(
				_("Enter the reference / cheque number for {0} payments.").format(_(self.mode_of_payment))
			)
		seen = set()
		for row in self.allocations:
			if row.fee_invoice in seen:
				frappe.throw(_("Row {0}: invoice {1} is listed twice.").format(row.idx, row.fee_invoice))
			seen.add(row.fee_invoice)
			inv = frappe.db.get_value(
				"Fee Invoice",
				row.fee_invoice,
				["student", "docstatus", "outstanding_amount", "billing_period"],
				as_dict=True,
			)
			if inv.student != self.student:
				frappe.throw(
					_("Row {0}: invoice {1} belongs to another student.").format(row.idx, row.fee_invoice)
				)
			if inv.docstatus != 1:
				frappe.throw(_("Row {0}: invoice {1} is not submitted.").format(row.idx, row.fee_invoice))
			row.billing_period = inv.billing_period
			row.outstanding_amount = inv.outstanding_amount
			if flt(row.allocated_amount) <= 0:
				frappe.throw(_("Row {0}: allocated amount must be greater than zero.").format(row.idx))
			if flt(row.allocated_amount) > flt(row.outstanding_amount) + 0.005:
				frappe.throw(
					_("Row {0}: allocated amount is more than the outstanding {1}.").format(
						row.idx, flt(row.outstanding_amount)
					)
				)
		self.allocated_amount = sum(flt(r.allocated_amount) for r in self.allocations)
		if self.allocated_amount > flt(self.paid_amount) + 0.005:
			frappe.throw(
				_("Allocated {0} is more than the amount received {1}.").format(
					self.allocated_amount, flt(self.paid_amount)
				)
			)
		self.unallocated_amount = flt(self.paid_amount) - self.allocated_amount

	def on_submit(self):
		self.db_set("received_by", frappe.session.user)
		for row in self.allocations:
			refresh_invoice(row.fee_invoice)

	def on_cancel(self):
		for row in self.allocations:
			refresh_invoice(row.fee_invoice)

	@frappe.whitelist()
	def allocate(self):
		"""Fill the allocation table, settling the oldest invoices first."""
		invoices = outstanding_invoices(self.student)
		allocations, _left = allocate_oldest_first(self.paid_amount, invoices)
		by_name = {i.name: i for i in invoices}
		self.set("allocations", [])
		for a in allocations:
			inv = by_name[a["fee_invoice"]]
			self.append(
				"allocations",
				{
					"fee_invoice": inv.name,
					"billing_period": inv.billing_period,
					"outstanding_amount": inv.outstanding_amount,
					"allocated_amount": a["allocated_amount"],
				},
			)
		self.allocated_amount = sum(flt(r.allocated_amount) for r in self.allocations)
		self.unallocated_amount = flt(self.paid_amount) - self.allocated_amount
		return self.as_dict()


@frappe.whitelist()
def get_outstanding(student: str) -> list[dict]:
	frappe.has_permission("Fee Invoice", "read", throw=True)
	return outstanding_invoices(student)
