# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate, nowdate


def execute(filters=None):
	filters = frappe._dict(filters or {})
	date = getdate(filters.date or nowdate())
	sections = frappe.get_all(
		"Class Section",
		filters={"is_active": 1},
		fields=["name", "school_class", "class_teacher_name", "student_count"],
		order_by="name",
	)
	registers = {
		r.class_section: r
		for r in frappe.get_all(
			"Attendance Register",
			filters={"attendance_date": date, "docstatus": ("<", 2)},
			fields=[
				"name",
				"class_section",
				"docstatus",
				"present_count",
				"absent_count",
				"leave_count",
				"marked_by",
			],
		)
	}
	rows = []
	for s in sections:
		r = registers.get(s.name)
		total = (r.present_count + r.absent_count + r.leave_count) if r else 0
		rows.append(
			{
				"class_section": s.name,
				"class_teacher": s.class_teacher_name,
				"students": s.student_count,
				"status": (_("Submitted") if r.docstatus == 1 else _("Draft")) if r else _("Not Marked"),
				"present": r.present_count if r else None,
				"absent": r.absent_count if r else None,
				"leave": r.leave_count if r else None,
				"percent": round(r.present_count / max(total - r.leave_count, 1) * 100, 1)
				if r and total
				else None,
				"register": r.name if r else None,
			}
		)
	marked = [x for x in rows if x["register"]]
	present = sum(x["present"] or 0 for x in marked)
	absent = sum(x["absent"] or 0 for x in marked)
	summary = [
		{
			"label": _("Sections Marked"),
			"value": f"{len(marked)} / {len(rows)}",
			"datatype": "Data",
			"indicator": "Green" if len(marked) == len(rows) else "Orange",
		},
		{"label": _("Present"), "value": present, "datatype": "Int", "indicator": "Green"},
		{"label": _("Absent"), "value": absent, "datatype": "Int", "indicator": "Red"},
		{
			"label": _("School Attendance"),
			"value": round(present / max(present + absent, 1) * 100, 1),
			"datatype": "Percent",
			"indicator": "Blue",
		},
	]
	return get_columns(), rows, None, None, summary


def get_columns():
	return [
		{
			"fieldname": "class_section",
			"label": _("Section"),
			"fieldtype": "Link",
			"options": "Class Section",
			"width": 170,
		},
		{"fieldname": "class_teacher", "label": _("Class Teacher"), "fieldtype": "Data", "width": 150},
		{"fieldname": "students", "label": _("Enrolled"), "fieldtype": "Int", "width": 85},
		{"fieldname": "status", "label": _("Register"), "fieldtype": "Data", "width": 105},
		{"fieldname": "present", "label": _("Present"), "fieldtype": "Int", "width": 80},
		{"fieldname": "absent", "label": _("Absent"), "fieldtype": "Int", "width": 80},
		{"fieldname": "leave", "label": _("Leave"), "fieldtype": "Int", "width": 70},
		{"fieldname": "percent", "label": _("Attendance %"), "fieldtype": "Percent", "width": 110},
		{
			"fieldname": "register",
			"label": _("Register No"),
			"fieldtype": "Link",
			"options": "Attendance Register",
			"width": 150,
		},
	]
