# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import date_diff, flt, nowdate

BUCKETS = [("0-30", 0, 30), ("31-60", 31, 60), ("61-90", 61, 90), ("90+", 91, 10**6)]


def bucket_key(label: str) -> str:
	return "d_" + label.replace("-", "_").replace("+", "_plus")


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions = {"docstatus": 1, "outstanding_amount": (">", 0)}
	if filters.overdue_only:
		conditions["due_date"] = ("<", nowdate())
	invoices = frappe.get_all(
		"Fee Invoice",
		filters=conditions,
		fields=["student", "student_name", "class_section", "due_date", "outstanding_amount"],
	)
	if filters.school_class:
		sections = set(
			frappe.get_all("Class Section", filters={"school_class": filters.school_class}, pluck="name")
		)
		invoices = [i for i in invoices if i.class_section in sections]
	if filters.class_section:
		invoices = [i for i in invoices if i.class_section == filters.class_section]

	today = nowdate()
	students = {}
	for inv in invoices:
		row = students.setdefault(
			inv.student,
			frappe._dict(
				student=inv.student,
				student_name=inv.student_name,
				class_section=inv.class_section,
				invoices=0,
				outstanding=0.0,
				oldest_due=inv.due_date,
				**{bucket_key(b[0]): 0.0 for b in BUCKETS},
				not_due=0.0,
			),
		)
		row.invoices += 1
		row.outstanding += flt(inv.outstanding_amount)
		row.oldest_due = min(row.oldest_due, inv.due_date)
		days = date_diff(today, inv.due_date)
		if days <= 0:
			row.not_due += flt(inv.outstanding_amount)
			continue
		for label, low, high in BUCKETS:
			if low <= days <= high:
				key = bucket_key(label)
				row[key] += flt(inv.outstanding_amount)
	rows = sorted(students.values(), key=lambda r: r.outstanding, reverse=True)
	for r in rows:
		r.days_overdue = max(date_diff(today, r.oldest_due), 0)
		r.guardian_mobile = _primary_mobile(r.student)
	keys = ["not_due"] + [bucket_key(b[0]) for b in BUCKETS]
	chart = (
		{
			"data": {
				"labels": [_("Not Due")] + [b[0] + " " + _("days") for b in BUCKETS],
				"datasets": [{"name": _("Outstanding"), "values": [sum(r[k] for r in rows) for k in keys]}],
			},
			"type": "bar",
			"colors": ["#dc2626"],
			"fieldtype": "Currency",
		}
		if rows
		else None
	)
	summary = [
		{"label": _("Students with Dues"), "value": len(rows), "datatype": "Int", "indicator": "Orange"},
		{
			"label": _("Total Outstanding"),
			"value": sum(r.outstanding for r in rows),
			"datatype": "Currency",
			"indicator": "Red",
		},
		{
			"label": _("Overdue 60+ Days"),
			"value": sum(r.get("d_61_90", 0) + r.get("d_90_plus", 0) for r in rows),
			"datatype": "Currency",
			"indicator": "Red",
		},
	]
	return get_columns(), rows, None, chart, summary


def _primary_mobile(student):
	guardian = frappe.db.get_value(
		"Student Guardian", {"parent": student, "parenttype": "Student", "is_primary": 1}, "guardian"
	)
	return frappe.db.get_value("Guardian", guardian, "mobile_no") if guardian else None


def get_columns():
	cols = [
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
		{"fieldname": "guardian_mobile", "label": _("Guardian Mobile"), "fieldtype": "Data", "width": 125},
		{"fieldname": "invoices", "label": _("Invoices"), "fieldtype": "Int", "width": 80},
		{"fieldname": "days_overdue", "label": _("Days Overdue"), "fieldtype": "Int", "width": 105},
		{"fieldname": "not_due", "label": _("Not Due"), "fieldtype": "Currency", "width": 100},
	]
	cols += [
		{"fieldname": bucket_key(b[0]), "label": b[0], "fieldtype": "Currency", "width": 100} for b in BUCKETS
	]
	cols.append(
		{"fieldname": "outstanding", "label": _("Total Outstanding"), "fieldtype": "Currency", "width": 130}
	)
	return cols
