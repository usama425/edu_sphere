# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.exam:
		return get_columns(filters), [], _("Select an exam."), None
	rows = get_subject_rows(filters) if filters.view != "Students" else get_student_rows(filters)
	return get_columns(filters), rows, None, get_chart(filters, rows), get_summary(filters)


def get_columns(filters):
	if filters.view == "Students":
		return [
			{"fieldname": "rank", "label": _("Rank"), "fieldtype": "Int", "width": 65},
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
			{"fieldname": "percentage", "label": _("Percentage"), "fieldtype": "Percent", "width": 100},
			{"fieldname": "overall_grade", "label": _("Grade"), "fieldtype": "Data", "width": 70},
			{"fieldname": "gpa", "label": _("GPA"), "fieldtype": "Float", "precision": 2, "width": 70},
			{"fieldname": "result", "label": _("Result"), "fieldtype": "Data", "width": 75},
			{
				"fieldname": "attendance_percent",
				"label": _("Attendance"),
				"fieldtype": "Percent",
				"width": 100,
			},
			{
				"fieldname": "grade_card",
				"label": _("Report Card"),
				"fieldtype": "Link",
				"options": "Grade Card",
				"width": 140,
			},
		]
	return [
		{
			"fieldname": "class_section",
			"label": _("Section"),
			"fieldtype": "Link",
			"options": "Class Section",
			"width": 150,
		},
		{
			"fieldname": "subject",
			"label": _("Subject"),
			"fieldtype": "Link",
			"options": "Subject",
			"width": 150,
		},
		{"fieldname": "students", "label": _("Appeared"), "fieldtype": "Int", "width": 85},
		{"fieldname": "absent", "label": _("Absent"), "fieldtype": "Int", "width": 75},
		{"fieldname": "average", "label": _("Average"), "fieldtype": "Float", "precision": 1, "width": 85},
		{"fieldname": "highest", "label": _("Highest"), "fieldtype": "Float", "precision": 1, "width": 85},
		{"fieldname": "lowest", "label": _("Lowest"), "fieldtype": "Float", "precision": 1, "width": 85},
		{"fieldname": "max_marks", "label": _("Max"), "fieldtype": "Float", "precision": 0, "width": 65},
		{"fieldname": "pass_percent", "label": _("Pass %"), "fieldtype": "Percent", "width": 85},
		{
			"fieldname": "marks_entry",
			"label": _("Marks Entry"),
			"fieldtype": "Link",
			"options": "Marks Entry",
			"width": 140,
		},
	]


def _section_condition(filters, alias):
	return (
		(f" and {alias}.class_section = %(class_section)s", {"class_section": filters.class_section})
		if filters.class_section
		else ("", {})
	)


def get_subject_rows(filters):
	cond, values = _section_condition(filters, "me")
	return frappe.db.sql(
		f"""select me.class_section, me.subject, me.name as marks_entry, me.max_marks,
			sum(case when mr.is_absent = 0 then 1 else 0 end) as students,
			sum(mr.is_absent) as absent,
			avg(case when mr.is_absent = 0 then mr.marks_obtained end) as average,
			max(case when mr.is_absent = 0 then mr.marks_obtained end) as highest,
			min(case when mr.is_absent = 0 then mr.marks_obtained end) as lowest,
			100 * sum(case when mr.is_absent = 0 and mr.marks_obtained >= me.pass_marks then 1 else 0 end)
				/ greatest(sum(case when mr.is_absent = 0 then 1 else 0 end), 1) as pass_percent
		from `tabMarks Entry` me
		join `tabMarks Entry Row` mr on mr.parent = me.name and mr.parenttype = 'Marks Entry'
		where me.exam = %(exam)s and me.docstatus = 1 {cond}
		group by me.class_section, me.subject, me.name, me.max_marks
		order by me.class_section, me.subject""",
		{"exam": filters.exam, **values},
		as_dict=True,
	)


def get_student_rows(filters):
	cond, values = _section_condition(filters, "gc")
	return frappe.db.sql(
		f"""select gc.rank, gc.student, gc.student_name, gc.class_section, gc.percentage, gc.overall_grade, gc.gpa,
			gc.result, gc.attendance_percent, gc.name as grade_card
		from `tabGrade Card` gc where gc.exam = %(exam)s and gc.docstatus < 2 {cond}
		order by gc.class_section, gc.rank, gc.student_name""",
		{"exam": filters.exam, **values},
		as_dict=True,
	)


def get_chart(filters, rows):
	if filters.view == "Students" or not rows:
		return None
	by_subject = {}
	for r in rows:
		by_subject.setdefault(r.subject, []).append(flt(r.pass_percent))
	labels = sorted(by_subject)
	return {
		"data": {
			"labels": labels,
			"datasets": [
				{
					"name": _("Pass %"),
					"values": [round(sum(v) / len(v), 1) for v in (by_subject[s] for s in labels)],
				}
			],
		},
		"type": "bar",
		"colors": ["#16a34a"],
	}


def get_summary(filters):
	cond, values = _section_condition(filters, "gc")
	stats = frappe.db.sql(
		f"""select count(*) as total, sum(case when result = 'Pass' then 1 else 0 end) as passed, avg(percentage) as average,
			max(percentage) as top
		from `tabGrade Card` gc where gc.exam = %(exam)s and gc.docstatus < 2 {cond}""",
		{"exam": filters.exam, **values},
		as_dict=True,
	)[0]
	if not stats.total:
		return []
	return [
		{"label": _("Students"), "value": stats.total, "datatype": "Int", "indicator": "Blue"},
		{
			"label": _("Pass Rate"),
			"value": round(flt(stats.passed) / stats.total * 100, 1),
			"datatype": "Percent",
			"indicator": "Green",
		},
		{
			"label": _("Average"),
			"value": round(flt(stats.average), 1),
			"datatype": "Percent",
			"indicator": "Blue",
		},
		{
			"label": _("Top Score"),
			"value": round(flt(stats.top), 1),
			"datatype": "Percent",
			"indicator": "Green",
		},
	]
