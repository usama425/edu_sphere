"""Who teaches what: used to stop a teacher marking attendance or entering marks for classes they do not teach."""

import frappe
from frappe import _

from edu_sphere.utils.permissions import ADMIN_ROLES


def get_teacher_for_user(user=None) -> str | None:
	return frappe.db.get_value("Teacher", {"user": user or frappe.session.user}, "name")


def is_teacher_only(user=None) -> bool:
	"""True for users who are teachers but not school admins / principals."""
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	return user != "Administrator" and "Teacher" in roles and not (roles & ADMIN_ROLES)


def teaches(teacher: str, class_section: str, subject: str | None = None) -> bool:
	"""Class teacher of the section, or has the subject (any subject if None) in its active timetable."""
	if not teacher:
		return False
	if frappe.db.get_value("Class Section", class_section, "class_teacher") == teacher:
		return (
			subject is None
			or _in_timetable(teacher, class_section, subject)
			or _teaches_subject(teacher, subject)
		)
	return _in_timetable(teacher, class_section, subject)


def _in_timetable(teacher, class_section, subject=None) -> bool:
	conditions = ["tt.class_section = %(section)s", "tt.is_active = 1", "ts.teacher = %(teacher)s"]
	values = {"section": class_section, "teacher": teacher}
	if subject:
		conditions.append("ts.subject = %(subject)s")
		values["subject"] = subject
	return bool(
		frappe.db.sql(
			f"""select ts.name from `tabTimetable Slot` ts
			join `tabTimetable` tt on tt.name = ts.parent and ts.parenttype = 'Timetable'
			where {" and ".join(conditions)} limit 1""",
			values,
		)
	)


def _teaches_subject(teacher, subject) -> bool:
	return bool(
		frappe.db.exists("Teacher Subject", {"parent": teacher, "parenttype": "Teacher", "subject": subject})
	)


def check_teacher_access(class_section: str, subject: str | None = None, action: str = ""):
	"""Throw if the current user is a teacher who does not teach this section (and subject)."""
	if not is_teacher_only():
		return None
	teacher = get_teacher_for_user()
	if not teacher:
		frappe.throw(
			_("Your user is not linked to a Teacher record. Ask the school admin to link it."),
			frappe.PermissionError,
		)
	if not teaches(teacher, class_section, subject):
		what = _("{0} in {1}").format(subject, class_section) if subject else class_section
		frappe.throw(
			_("You do not teach {0}, so you cannot {1}.").format(what, action or _("do this")),
			frappe.PermissionError,
		)
	return teacher
