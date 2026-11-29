# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import getdate

from edu_sphere.utils.calculations import attendance_percent
from edu_sphere.utils.settings import current_term, setting_float, setting_int, term_dates

STATUSES = ("Present", "Late", "Half Day", "Absent", "Leave")


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not (filters.from_date and filters.to_date):
		start, end = term_dates(filters.academic_term or current_term())
		filters.from_date = filters.from_date or start
		filters.to_date = filters.to_date or end
	if not (filters.from_date and filters.to_date):
		frappe.throw(_("Choose a term or a date range."))
	rows = get_data(filters)
	minimum = setting_float("min_attendance_percent", 75)
	below = sum(1 for r in rows if r.percent < minimum)
	summary = [
		{"label": _("Students"), "value": len(rows), "datatype": "Int", "indicator": "Blue"},
		{
			"label": _("Average Attendance"),
			"value": round(sum(r.percent for r in rows) / len(rows), 1) if rows else 0,
			"datatype": "Percent",
			"indicator": "Green",
		},
		{
			"label": _("Below {0}%").format(minimum),
			"value": below,
			"datatype": "Int",
			"indicator": "Red" if below else "Green",
		},
	]
	return get_columns(), rows, None, get_chart(rows, minimum), summary


def get_columns():
	cols = [
		{
			"fieldname": "student",
			"label": _("Student"),
			"fieldtype": "Link",
			"options": "Student",
			"width": 140,
		},
		{"fieldname": "student_name", "label": _("Name"), "fieldtype": "Data", "width": 170},
		{
			"fieldname": "class_section",
			"label": _("Section"),
			"fieldtype": "Link",
			"options": "Class Section",
			"width": 150,
		},
		{"fieldname": "roll_number", "label": _("Roll"), "fieldtype": "Int", "width": 60},
		{"fieldname": "working_days", "label": _("Days"), "fieldtype": "Int", "width": 65},
	]
	cols += [
		{"fieldname": s.lower().replace(" ", "_"), "label": _(s), "fieldtype": "Int", "width": 80}
		for s in STATUSES
	]
	cols.append({"fieldname": "percent", "label": _("Attendance %"), "fieldtype": "Percent", "width": 110})
	return cols


def get_data(filters):
	conditions = ["r.docstatus = 1", "r.attendance_date between %(from_date)s and %(to_date)s"]
	values = {"from_date": getdate(filters.from_date), "to_date": getdate(filters.to_date)}
	if filters.class_section:
		conditions.append("r.class_section = %(class_section)s")
		values["class_section"] = filters.class_section
	if filters.school_class:
		conditions.append("s.school_class = %(school_class)s")
		values["school_class"] = filters.school_class
	data = frappe.db.sql(
		f"""select e.student, s.student_name, s.class_section, s.roll_number, e.status, count(*) as days
		from `tabAttendance Register Entry` e
		join `tabAttendance Register` r on r.name = e.parent and e.parenttype = 'Attendance Register'
		join `tabStudent` s on s.name = e.student
		where {" and ".join(conditions)}
		group by e.student, s.student_name, s.class_section, s.roll_number, e.status""",
		values,
		as_dict=True,
	)
	late_present = bool(setting_int("late_counts_as_present", 1))
	students = {}
	for d in data:
		row = students.setdefault(
			d.student,
			frappe._dict(
				student=d.student,
				student_name=d.student_name,
				class_section=d.class_section,
				roll_number=d.roll_number,
				counts={},
			),
		)
		row.counts[d.status] = d.days
	rows = []
	for row in students.values():
		for s in STATUSES:
			row[s.lower().replace(" ", "_")] = row.counts.get(s, 0)
		row.working_days = sum(row.counts.values())
		row.percent = attendance_percent(row.counts, late_present)
		del row["counts"]
		rows.append(row)
	if filters.below_minimum:
		minimum = setting_float("min_attendance_percent", 75)
		rows = [r for r in rows if r.percent < minimum]
	rows.sort(key=lambda r: (r.class_section or "", r.roll_number or 0))
	return rows


def get_chart(rows, minimum):
	buckets = {"< 60%": 0, "60–74%": 0, "75–89%": 0, "90%+": 0}
	for r in rows:
		key = (
			"90%+"
			if r.percent >= 90
			else "75–89%"
			if r.percent >= 75
			else "60–74%"
			if r.percent >= 60
			else "< 60%"
		)
		buckets[key] += 1
	if not rows:
		return None
	return {
		"data": {
			"labels": list(buckets),
			"datasets": [{"name": _("Students"), "values": list(buckets.values())}],
		},
		"type": "bar",
		"colors": ["#2563eb"],
	}
