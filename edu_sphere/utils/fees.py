"""Fee invoice generation and payment bookkeeping."""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate

from edu_sphere.utils.calculations import billing_period, concession_amount, invoice_status
from edu_sphere.utils.settings import setting_int


def create_invoices(
	structure: str, period_start=None, posting_date=None, due_date=None, class_sections=None, submit=True
) -> dict:
	"""One invoice per active student of the structure's class (optionally limited to some sections).

	Re-running for the same period never duplicates: students who already have an invoice for this
	structure and billing period are skipped.
	"""
	fs = frappe.get_doc("Fee Structure", structure)
	if not fs.is_active:
		frappe.throw(_("Fee Structure {0} is not active.").format(structure))
	posting_date = getdate(posting_date or nowdate())
	label, _start, _end = billing_period(fs.frequency, period_start or posting_date)
	due_date = getdate(due_date or add_days(posting_date, setting_int("fee_due_days", 10)))
	if due_date < posting_date:
		frappe.throw(_("Due date cannot be before the invoice date."))

	section_filters = {"school_class": fs.school_class, "academic_year": fs.academic_year}
	if class_sections:
		section_filters["name"] = ("in", class_sections)
	sections = frappe.get_all("Class Section", filters=section_filters, pluck="name")
	students = frappe.get_all(
		"Student",
		filters={"class_section": ("in", sections or [""]), "status": "Active"},
		fields=["name", "fee_concession_percent"],
	)
	concession_categories = set(
		frappe.get_all("Fee Category", filters={"concession_applicable": 1}, pluck="name")
	)

	created, skipped, failed = [], 0, 0
	for st in students:
		if frappe.db.exists(
			"Fee Invoice",
			{"student": st.name, "fee_structure": fs.name, "billing_period": label, "docstatus": ("<", 2)},
		):
			skipped += 1
			continue
		savepoint = "fee_invoice"
		frappe.db.savepoint(savepoint)
		try:
			inv = frappe.new_doc("Fee Invoice")
			inv.update(
				{
					"student": st.name,
					"posting_date": posting_date,
					"due_date": due_date,
					"billing_period": label,
					"fee_structure": fs.name,
					"academic_year": fs.academic_year,
				}
			)
			for comp in fs.components:
				inv.append(
					"items",
					{
						"fee_category": comp.fee_category,
						"description": comp.description,
						"amount": comp.amount,
						"concession": concession_amount(
							comp.amount, st.fee_concession_percent, comp.fee_category in concession_categories
						),
					},
				)
			inv.flags.ignore_permissions = True
			inv.insert()
			if submit:
				inv.submit()
			created.append(inv.name)
		except Exception:
			frappe.db.rollback(save_point=savepoint)
			frappe.log_error(title=f"EduSphere: fee invoice for {st.name} failed")
			if hasattr(frappe, "clear_last_message"):
				frappe.clear_last_message()
			failed += 1
	return {
		"created": len(created),
		"skipped": skipped,
		"failed": failed,
		"period": label,
		"invoices": created[:200],
	}


def refresh_invoice(invoice: str):
	"""Recompute paid / outstanding / status from submitted payments."""
	inv = frappe.db.get_value("Fee Invoice", invoice, ["grand_total", "due_date", "docstatus"], as_dict=True)
	if not inv:
		return
	paid = flt(
		frappe.db.sql(
			"""select coalesce(sum(a.allocated_amount), 0) from `tabFee Payment Allocation` a
			join `tabFee Payment` p on p.name = a.parent and a.parenttype = 'Fee Payment'
			where a.fee_invoice = %s and p.docstatus = 1""",
			invoice,
		)[0][0]
	)
	outstanding = flt(inv.grand_total) - paid
	frappe.db.set_value(
		"Fee Invoice",
		invoice,
		{
			"paid_amount": paid,
			"outstanding_amount": outstanding,
			"status": invoice_status(inv.grand_total, outstanding, inv.due_date, nowdate(), inv.docstatus),
		},
		update_modified=False,
	)


def outstanding_invoices(student: str) -> list[dict]:
	return frappe.get_all(
		"Fee Invoice",
		filters={"student": student, "docstatus": 1, "outstanding_amount": (">", 0)},
		fields=["name", "billing_period", "due_date", "grand_total", "outstanding_amount", "status"],
		order_by="due_date asc, name asc",
	)
