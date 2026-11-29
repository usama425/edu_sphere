"""Test data builders (plain Frappe)."""

import frappe
from frappe.utils import add_days, add_months, getdate, nowdate

YEAR = "_Test Year"


def make_year():
	today = getdate(nowdate())
	if not frappe.db.exists("Academic Year", YEAR):
		frappe.get_doc(
			{
				"doctype": "Academic Year",
				"year_name": YEAR,
				"start_date": add_months(today, -6),
				"end_date": add_months(today, 6),
			}
		).insert()
	term = f"{YEAR} Term 1"
	if not frappe.db.exists("Academic Term", term):
		frappe.get_doc(
			{
				"doctype": "Academic Term",
				"academic_year": YEAR,
				"term_name": "Term 1",
				"start_date": add_months(today, -2),
				"end_date": add_months(today, 2),
			}
		).insert()
	settings = frappe.get_single("School Settings")
	settings.current_academic_year, settings.current_academic_term = YEAR, term
	settings.save()
	return YEAR, term


def make_class(name="_Test Grade 5", subjects=("Mathematics", "English")):
	if not frappe.db.exists("School Class", name):
		frappe.get_doc(
			{
				"doctype": "School Class",
				"class_name": name,
				"level": 5,
				"subjects": [{"subject": s, "weekly_periods": 0, "max_marks": 100} for s in subjects],
			}
		).insert()
	return name


def make_section(section="A", school_class=None, capacity=40):
	year, _term = make_year()
	school_class = school_class or make_class()
	name = f"{school_class}-{section} ({year})"
	if not frappe.db.exists("Class Section", name):
		frappe.get_doc(
			{
				"doctype": "Class Section",
				"school_class": school_class,
				"section": section,
				"academic_year": year,
				"capacity": capacity,
			}
		).insert()
	return name


def make_teacher(name="_Test Teacher", email="teacher@example.com"):
	existing = frappe.db.get_value("Teacher", {"email": email})
	if existing:
		return existing
	return (
		frappe.get_doc(
			{"doctype": "Teacher", "teacher_name": name, "email": email, "max_periods_per_week": 30}
		)
		.insert()
		.name
	)


def make_student(first_name, section, concession=0):
	existing = frappe.db.get_value("Student", {"first_name": first_name, "class_section": section})
	if existing:
		return existing
	return (
		frappe.get_doc(
			{
				"doctype": "Student",
				"first_name": first_name,
				"last_name": "Test",
				"date_of_birth": add_days(nowdate(), -10 * 365),
				"gender": "Female",
				"class_section": section,
				"fee_concession_percent": concession,
			}
		)
		.insert()
		.name
	)
