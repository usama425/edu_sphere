"""Row-level permissions for the parent / student portal and for teachers.

* Guardians see only their own children and those children's report cards, invoices, payments and leave.
* Students see only themselves.
* Teachers (without an admin role) see only the marks entries they created.
"""

import frappe

STAFF_ROLES = {
	"System Manager",
	"School Admin",
	"Principal",
	"Admissions Officer",
	"Teacher",
	"School Accountant",
}
ADMIN_ROLES = {"System Manager", "School Admin", "Principal"}


def _roles(user=None) -> set:
	return set(frappe.get_roles(user or frappe.session.user))


def is_staff(user=None) -> bool:
	user = user or frappe.session.user
	return user == "Administrator" or bool(_roles(user) & STAFF_ROLES)


def has_app_permission() -> bool:
	return is_staff()


def is_portal_user(user=None) -> bool:
	user = user or frappe.session.user
	return not is_staff(user) and bool(_roles(user) & {"Guardian", "Student"})


def get_guardian_for_user(user=None) -> str | None:
	return frappe.db.get_value("Guardian", {"user": user or frappe.session.user}, "name")


def get_portal_students(user=None) -> list[str]:
	"""Students the user may see: their children (guardian) or themselves (student)."""
	user = user or frappe.session.user
	students = set(frappe.get_all("Student", filters={"user": user}, pluck="name"))
	guardian = get_guardian_for_user(user)
	if guardian:
		students.update(
			frappe.get_all(
				"Student Guardian", filters={"guardian": guardian, "parenttype": "Student"}, pluck="parent"
			)
		)
	return sorted(students)


def _in(values) -> str:
	return "({})".format(", ".join(frappe.db.escape(v) for v in values)) if values else "('')"


def _student_condition(doctype: str, field: str = "student", submitted_only: bool = False, user=None) -> str:
	user = user or frappe.session.user
	if not is_portal_user(user):
		return ""
	condition = f"`tab{doctype}`.`{field}` in {_in(get_portal_students(user))}"
	if submitted_only:
		condition += f" and `tab{doctype}`.`docstatus` = 1"
	return condition


def student_query(user=None, doctype=None):
	return _student_condition("Student", "name", user=user)


def grade_card_query(user=None, doctype=None):
	return _student_condition("Grade Card", submitted_only=True, user=user)


def fee_invoice_query(user=None, doctype=None):
	return _student_condition("Fee Invoice", submitted_only=True, user=user)


def fee_payment_query(user=None, doctype=None):
	return _student_condition("Fee Payment", submitted_only=True, user=user)


def leave_query(user=None, doctype=None):
	return _student_condition("Student Leave Application", user=user)


def guardian_query(user=None, doctype=None):
	user = user or frappe.session.user
	if not is_portal_user(user):
		return ""
	return f"`tabGuardian`.`user` = {frappe.db.escape(user)}"


def timetable_query(user=None, doctype=None):
	user = user or frappe.session.user
	if not is_portal_user(user):
		return ""
	sections = {
		s
		for s in frappe.get_all(
			"Student", filters={"name": ("in", get_portal_students(user) or [""])}, pluck="class_section"
		)
		if s
	}
	return f"`tabTimetable`.`class_section` in {_in(sorted(sections))}"


def marks_entry_query(user=None, doctype=None):
	"""Teachers see the papers they teach: their own entries, entries assigned to them, subjects they teach in the
	section's active timetable, and every paper of the sections they are class teacher of."""
	user = user or frappe.session.user
	roles = _roles(user)
	if user == "Administrator" or roles & ADMIN_ROLES or "Teacher" not in roles:
		return ""
	teacher = frappe.db.escape(frappe.db.get_value("Teacher", {"user": user}, "name") or "")
	return f"""(`tabMarks Entry`.`owner` = {frappe.db.escape(user)}
		or `tabMarks Entry`.`teacher` = {teacher}
		or `tabMarks Entry`.`class_section` in (select cs.name from `tabClass Section` cs where cs.class_teacher = {teacher})
		or exists (
			select 1 from `tabTimetable Slot` ts
			join `tabTimetable` tt on tt.name = ts.parent and ts.parenttype = 'Timetable'
			where tt.is_active = 1 and tt.class_section = `tabMarks Entry`.`class_section`
				and ts.subject = `tabMarks Entry`.`subject` and ts.teacher = {teacher}))"""


def has_student_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if not is_portal_user(user):
		return True
	return ptype in ("read", "print") and doc.name in get_portal_students(user)


def has_student_doc_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if not is_portal_user(user):
		return True
	if ptype not in ("read", "print") or doc.student not in get_portal_students(user):
		return False
	# Drafts (unpublished report cards, unissued invoices) stay hidden from families
	return doc.doctype == "Student Leave Application" or doc.docstatus == 1


def has_guardian_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if not is_portal_user(user):
		return True
	return ptype in ("read", "print") and doc.user == user


def has_timetable_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if not is_portal_user(user):
		return True
	sections = set(
		frappe.get_all(
			"Student", filters={"name": ("in", get_portal_students(user) or [""])}, pluck="class_section"
		)
	)
	return ptype in ("read", "print") and doc.class_section in sections


def require_portal_student(student: str) -> str:
	"""Throw unless the logged-in user may see this student (used by portal pages and APIs)."""
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("Please log in to continue."), frappe.PermissionError)
	if is_staff() or student in get_portal_students():
		return student
	frappe.throw(frappe._("You do not have access to this student."), frappe.PermissionError)


def unlink_user_on_delete(doc, method=None):
	for doctype in ("Guardian", "Student", "Teacher"):
		frappe.db.set_value(doctype, {"user": doc.name}, "user", None)
