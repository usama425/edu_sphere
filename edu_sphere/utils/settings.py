import frappe
from frappe.utils import cint, flt


def get_settings():
	return frappe.get_cached_doc("School Settings")


def setting(fieldname, default=None):
	value = get_settings().get(fieldname)
	return default if value in (None, "") else value


def setting_int(fieldname, default=0) -> int:
	return cint(setting(fieldname, default))


def setting_float(fieldname, default=0.0) -> float:
	return flt(setting(fieldname, default))


def current_term():
	return setting("current_academic_term")


def current_year():
	return setting("current_academic_year")


def term_dates(term: str | None):
	if not term:
		return None, None
	return frappe.db.get_value("Academic Term", term, ["start_date", "end_date"]) or (None, None)


def get_grading_intervals(scale: str | None = None, school_class: str | None = None) -> list[dict]:
	scale = (
		scale
		or (school_class and frappe.db.get_value("School Class", school_class, "grading_scale"))
		or setting("default_grading_scale")
	)
	if not scale:
		return []
	return frappe.get_all(
		"Grading Scale Interval",
		filters={"parent": scale, "parenttype": "Grading Scale"},
		fields=["grade", "min_percent", "grade_point", "description", "is_fail"],
		order_by="min_percent desc",
	)
