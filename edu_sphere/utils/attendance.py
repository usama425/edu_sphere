import frappe
from frappe.utils import getdate

from edu_sphere.utils.calculations import attendance_percent
from edu_sphere.utils.settings import current_term, setting_int, term_dates


def get_counts(student: str, from_date=None, to_date=None) -> dict:
	conditions = ["e.student = %(student)s", "r.docstatus = 1"]
	values = {"student": student}
	if from_date:
		conditions.append("r.attendance_date >= %(from_date)s")
		values["from_date"] = getdate(from_date)
	if to_date:
		conditions.append("r.attendance_date <= %(to_date)s")
		values["to_date"] = getdate(to_date)
	rows = frappe.db.sql(
		f"""select e.status, count(*) from `tabAttendance Register Entry` e
		join `tabAttendance Register` r on r.name = e.parent and e.parenttype = 'Attendance Register'
		where {" and ".join(conditions)} group by e.status""",
		values,
	)
	return {status: count for status, count in rows}


def get_percent(student: str, from_date=None, to_date=None) -> float:
	return attendance_percent(
		get_counts(student, from_date, to_date), bool(setting_int("late_counts_as_present", 1))
	)


def term_percent(student: str, term: str | None = None) -> float:
	start, end = term_dates(term or current_term())
	return get_percent(student, start, end)


def get_daily_records(student: str, from_date, to_date) -> list[dict]:
	return frappe.db.sql(
		"""select r.attendance_date as date, e.status, e.remarks from `tabAttendance Register Entry` e
		join `tabAttendance Register` r on r.name = e.parent and e.parenttype = 'Attendance Register'
		where e.student = %s and r.docstatus = 1 and r.attendance_date between %s and %s
		order by r.attendance_date""",
		(student, getdate(from_date), getdate(to_date)),
		as_dict=True,
	)
