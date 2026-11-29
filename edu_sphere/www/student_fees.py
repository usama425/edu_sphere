from urllib.parse import urlencode

import frappe
from frappe import _

from edu_sphere.utils.portal import build_portal_context


def _pdf(doctype, name, fmt):
	return "/api/method/frappe.utils.print_format.download_pdf?" + urlencode(
		{"doctype": doctype, "name": name, "format": fmt}
	)


no_cache = 1


def get_context(context):
	build_portal_context(context, _("Fees"))
	if not context.student:
		return context
	invoices = frappe.get_all(
		"Fee Invoice",
		filters={"student": context.student.name, "docstatus": 1},
		fields=[
			"name",
			"billing_period",
			"posting_date",
			"due_date",
			"grand_total",
			"outstanding_amount",
			"status",
		],
		order_by="due_date desc",
		limit=50,
	)
	for inv in invoices:
		inv.pdf = _pdf("Fee Invoice", inv.name, "EduSphere Fee Invoice")
	payments = frappe.get_all(
		"Fee Payment",
		filters={"student": context.student.name, "docstatus": 1},
		fields=["name", "payment_date", "mode_of_payment", "paid_amount"],
		order_by="payment_date desc",
		limit=50,
	)
	for p in payments:
		p.pdf = _pdf("Fee Payment", p.name, "EduSphere Fee Receipt")
	context.invoices = invoices
	context.payments = payments
	context.total_outstanding = sum(i.outstanding_amount for i in invoices)
	context.currency = context.school.currency
	return context
