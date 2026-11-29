import calendar

import frappe
from frappe import _
from frappe.utils import add_months, get_first_day, get_last_day, getdate, nowdate

from edu_sphere.utils.attendance import get_counts, get_daily_records, term_percent
from edu_sphere.utils.calculations import attendance_percent
from edu_sphere.utils.portal import build_portal_context
from edu_sphere.utils.settings import setting_int

no_cache = 1


def get_context(context):
	build_portal_context(context, _("Attendance"))
	if not context.student:
		return context
	try:
		month = getdate((frappe.form_dict.get("month") or nowdate()[:7]) + "-01")
	except Exception:
		month = getdate(get_first_day(nowdate()))
	start, end = getdate(get_first_day(month)), getdate(get_last_day(month))
	records = {str(r.date): r for r in get_daily_records(context.student.name, start, end)}

	weeks = []
	for week in calendar.Calendar(firstweekday=0).monthdatescalendar(start.year, start.month):
		weeks.append(
			[{"date": d, "in_month": d.month == start.month, "record": records.get(str(d))} for d in week]
		)
	counts = get_counts(context.student.name, start, end)
	context.update(
		{
			"month": start,
			"prev_month": add_months(start, -1).strftime("%Y-%m"),
			"next_month": add_months(start, 1).strftime("%Y-%m"),
			"weeks": weeks,
			"counts": counts,
			"month_percent": attendance_percent(counts, bool(setting_int("late_counts_as_present", 1))),
			"term_percent": term_percent(context.student.name),
			"extra_query": "&month=" + start.strftime("%Y-%m"),
		}
	)
	return context
