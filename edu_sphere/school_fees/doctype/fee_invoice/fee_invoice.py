# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate, nowdate

from edu_sphere.utils.calculations import invoice_status


class FeeInvoice(Document):
	def validate(self):
		if getdate(self.due_date) < getdate(self.posting_date):
			frappe.throw(_("Due Date cannot be before the Invoice Date."))
		self.total_amount = self.total_concession = 0
		for row in self.items:
			if flt(row.amount) <= 0:
				frappe.throw(_("Row {0}: amount must be greater than zero.").format(row.idx))
			if flt(row.concession) < 0 or flt(row.concession) > flt(row.amount):
				frappe.throw(_("Row {0}: concession must be between 0 and the amount.").format(row.idx))
			row.net_amount = flt(row.amount) - flt(row.concession)
			self.total_amount += flt(row.amount)
			self.total_concession += flt(row.concession)
		self.grand_total = flt(self.total_amount - self.total_concession, self.precision("grand_total"))
		self.paid_amount = 0
		self.outstanding_amount = self.grand_total
		self.status = "Draft"

	def before_submit(self):
		if self.grand_total <= 0:
			frappe.throw(_("Nothing to bill: the total is zero."))

	def on_submit(self):
		self.db_set(
			"status", invoice_status(self.grand_total, self.outstanding_amount, self.due_date, nowdate())
		)

	def before_cancel(self):
		payments = frappe.db.sql(
			"""select distinct p.name from `tabFee Payment Allocation` a
			join `tabFee Payment` p on p.name = a.parent and a.parenttype = 'Fee Payment'
			where a.fee_invoice = %s and p.docstatus = 1""",
			self.name,
		)
		if payments:
			frappe.throw(_("Cancel the payments first: {0}").format(", ".join(p[0] for p in payments)))
		# a cancelled invoice no longer needs its late fee reference to block anything
		self.ignore_linked_doctypes = ("Fee Invoice",)

	def on_cancel(self):
		self.db_set("status", "Cancelled")
		if self.is_late_fee:
			frappe.db.set_value("Fee Invoice", {"late_fee_invoice": self.name}, "late_fee_invoice", None)
