# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import add_months, flt, getdate, nowdate


def execute(filters=None):
	filters = frappe._dict(filters or {})
	filters.from_date = getdate(filters.from_date or add_months(nowdate(), -1))
	filters.to_date = getdate(filters.to_date or nowdate())
	conditions = ["p.docstatus = 1", "p.payment_date between %(from_date)s and %(to_date)s"]
	values = {"from_date": filters.from_date, "to_date": filters.to_date}
	if filters.mode_of_payment:
		conditions.append("p.mode_of_payment = %(mode)s")
		values["mode"] = filters.mode_of_payment
	if filters.school_class:
		conditions.append("s.school_class = %(school_class)s")
		values["school_class"] = filters.school_class
	rows = frappe.db.sql(
		f"""select p.name as payment, p.payment_date, p.student, p.student_name, s.class_section, p.mode_of_payment,
			p.reference_no, p.paid_amount, p.allocated_amount, p.unallocated_amount, p.received_by
		from `tabFee Payment` p join `tabStudent` s on s.name = p.student
		where {" and ".join(conditions)} order by p.payment_date desc, p.name desc""",
		values,
		as_dict=True,
	)
	by_mode, by_day = {}, {}
	for r in rows:
		by_mode[r.mode_of_payment] = by_mode.get(r.mode_of_payment, 0) + flt(r.paid_amount)
		day = str(r.payment_date)
		by_day[day] = by_day.get(day, 0) + flt(r.paid_amount)
	days = sorted(by_day)
	chart = (
		{
			"data": {
				"labels": days,
				"datasets": [{"name": _("Collected"), "values": [by_day[d] for d in days]}],
			},
			"type": "bar",
			"colors": ["#16a34a"],
			"fieldtype": "Currency",
		}
		if rows
		else None
	)
	summary = [
		{
			"label": _("Total Collected"),
			"value": sum(by_mode.values()),
			"datatype": "Currency",
			"indicator": "Green",
		}
	]
	summary += [
		{"label": _(m), "value": v, "datatype": "Currency", "indicator": "Blue"}
		for m, v in sorted(by_mode.items())
	]
	return get_columns(), rows, None, chart, summary


def get_columns():
	return [
		{
			"fieldname": "payment",
			"label": _("Receipt"),
			"fieldtype": "Link",
			"options": "Fee Payment",
			"width": 150,
		},
		{"fieldname": "payment_date", "label": _("Date"), "fieldtype": "Date", "width": 100},
		{
			"fieldname": "student",
			"label": _("Student"),
			"fieldtype": "Link",
			"options": "Student",
			"width": 140,
		},
		{"fieldname": "student_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{
			"fieldname": "class_section",
			"label": _("Section"),
			"fieldtype": "Link",
			"options": "Class Section",
			"width": 150,
		},
		{"fieldname": "mode_of_payment", "label": _("Mode"), "fieldtype": "Data", "width": 110},
		{"fieldname": "reference_no", "label": _("Reference"), "fieldtype": "Data", "width": 110},
		{"fieldname": "paid_amount", "label": _("Amount"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "unallocated_amount", "label": _("Advance"), "fieldtype": "Currency", "width": 100},
		{
			"fieldname": "received_by",
			"label": _("Received By"),
			"fieldtype": "Link",
			"options": "User",
			"width": 150,
		},
	]
