# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from edu_sphere.utils.settings import current_term


def execute(filters=None):
	filters = frappe._dict(filters or {})
	term = filters.academic_term or current_term()
	if not term:
		frappe.throw(_("Choose a term (or set the current term in School Settings)."))
	data = frappe.db.sql(
		"""select ts.teacher, count(*) as periods, count(distinct tt.class_section) as sections,
			count(distinct ts.subject) as subjects, count(distinct ts.day) as days
		from `tabTimetable Slot` ts
		join `tabTimetable` tt on tt.name = ts.parent and ts.parenttype = 'Timetable'
		where tt.is_active = 1 and tt.academic_term = %s and coalesce(ts.teacher, '') != ''
		group by ts.teacher""",
		term,
		as_dict=True,
	)
	load = {d.teacher: d for d in data}
	rows = []
	for t in frappe.get_all(
		"Teacher", filters={"status": "Active"}, fields=["name", "teacher_name", "max_periods_per_week"]
	):
		d = load.get(t.name) or frappe._dict(periods=0, sections=0, subjects=0, days=0)
		rows.append(
			{
				"teacher": t.name,
				"teacher_name": t.teacher_name,
				"periods": d.periods,
				"max_periods": t.max_periods_per_week,
				"utilisation": round(d.periods / t.max_periods_per_week * 100, 1)
				if t.max_periods_per_week
				else 0,
				"sections": d.sections,
				"subjects": d.subjects,
				"days": d.days,
			}
		)
	rows.sort(key=lambda r: r["periods"], reverse=True)
	chart = (
		{
			"data": {
				"labels": [r["teacher_name"] for r in rows[:25]],
				"datasets": [
					{"name": _("Periods"), "values": [r["periods"] for r in rows[:25]]},
					{"name": _("Max"), "values": [r["max_periods"] or 0 for r in rows[:25]]},
				],
			},
			"type": "bar",
			"colors": ["#2563eb", "#cbd5e1"],
		}
		if rows
		else None
	)
	return get_columns(), rows, None, chart


def get_columns():
	return [
		{
			"fieldname": "teacher",
			"label": _("Teacher"),
			"fieldtype": "Link",
			"options": "Teacher",
			"width": 110,
		},
		{"fieldname": "teacher_name", "label": _("Name"), "fieldtype": "Data", "width": 170},
		{"fieldname": "periods", "label": _("Periods / Week"), "fieldtype": "Int", "width": 120},
		{"fieldname": "max_periods", "label": _("Max"), "fieldtype": "Int", "width": 70},
		{"fieldname": "utilisation", "label": _("Load %"), "fieldtype": "Percent", "width": 90},
		{"fieldname": "sections", "label": _("Sections"), "fieldtype": "Int", "width": 85},
		{"fieldname": "subjects", "label": _("Subjects"), "fieldtype": "Int", "width": 85},
		{"fieldname": "days", "label": _("Days"), "fieldtype": "Int", "width": 65},
	]
