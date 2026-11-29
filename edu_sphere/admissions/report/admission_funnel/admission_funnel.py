# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

STAGES = ["Submitted", "Under Review", "Interview Scheduled", "Approved", "Enrolled"]
REACHED = {
	# an application in a later status has passed through the earlier ones
	"Submitted": STAGES,
	"Under Review": STAGES[1:],
	"Interview Scheduled": ["Interview Scheduled", "Approved", "Enrolled"],
	"Approved": ["Approved", "Enrolled"],
	"Enrolled": ["Enrolled"],
}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions = {"status": ("!=", "Draft")}
	if filters.academic_year:
		conditions["academic_year"] = filters.academic_year
	apps = frappe.get_all(
		"Admission Application", filters=conditions, fields=["applying_for", "status", "source"]
	)
	classes = sorted({a.applying_for for a in apps})
	rows = []
	for school_class in classes:
		mine = [a for a in apps if a.applying_for == school_class]
		row = {"school_class": school_class, "applications": len(mine)}
		for stage, statuses in REACHED.items():
			row[stage.lower().replace(" ", "_")] = sum(1 for a in mine if a.status in statuses)
		row["rejected"] = sum(1 for a in mine if a.status == "Rejected")
		row["withdrawn"] = sum(1 for a in mine if a.status == "Withdrawn")
		row["online"] = sum(1 for a in mine if a.source == "Online")
		row["conversion"] = round(row["enrolled"] / len(mine) * 100, 1) if mine else 0
		rows.append(row)
	totals = {s: sum(1 for a in apps if a.status in REACHED[s]) for s in STAGES}
	chart = (
		{
			"data": {
				"labels": [_(s) for s in STAGES],
				"datasets": [{"name": _("Applications"), "values": [totals[s] for s in STAGES]}],
			},
			"type": "bar",
			"colors": ["#1e40af"],
		}
		if apps
		else None
	)
	summary = [
		{"label": _("Applications"), "value": len(apps), "datatype": "Int", "indicator": "Blue"},
		{"label": _("Enrolled"), "value": totals["Enrolled"], "datatype": "Int", "indicator": "Green"},
		{
			"label": _("Conversion"),
			"value": round(totals["Enrolled"] / len(apps) * 100, 1) if apps else 0,
			"datatype": "Percent",
			"indicator": "Green",
		},
		{
			"label": _("Online"),
			"value": sum(1 for a in apps if a.source == "Online"),
			"datatype": "Int",
			"indicator": "Blue",
		},
	]
	return get_columns(), rows, None, chart, summary


def get_columns():
	cols = [
		{
			"fieldname": "school_class",
			"label": _("Class"),
			"fieldtype": "Link",
			"options": "School Class",
			"width": 140,
		},
		{"fieldname": "applications", "label": _("Applications"), "fieldtype": "Int", "width": 105},
	]
	cols += [
		{"fieldname": s.lower().replace(" ", "_"), "label": _(s), "fieldtype": "Int", "width": 110}
		for s in STAGES[1:]
	]
	cols += [
		{"fieldname": "rejected", "label": _("Rejected"), "fieldtype": "Int", "width": 85},
		{"fieldname": "withdrawn", "label": _("Withdrawn"), "fieldtype": "Int", "width": 90},
		{"fieldname": "online", "label": _("Applied Online"), "fieldtype": "Int", "width": 110},
		{"fieldname": "conversion", "label": _("Conversion %"), "fieldtype": "Percent", "width": 110},
	]
	return cols
