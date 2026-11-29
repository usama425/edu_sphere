import frappe
from frappe import _

from edu_sphere.utils.notify import can_send_email


def invite_portal_user(doc, role: str, full_name: str, email: str) -> str:
	"""Create (or reuse) a website user with a portal role and link it to ``doc.user``."""
	if doc.get("user"):
		frappe.throw(_("A portal login already exists: {0}").format(doc.user))
	if not email:
		frappe.throw(_("Add an email address first. It becomes the login."))

	email_ok = can_send_email()
	if frappe.db.exists("User", email):
		user = frappe.get_doc("User", email)
	else:
		first, _sep, last = (full_name or email).partition(" ")
		user = frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": first,
				"last_name": last,
				"user_type": "Website User",
				"send_welcome_email": int(email_ok),
			}
		)
		user.flags.ignore_permissions = True
		user.insert()
	user.add_roles(role)
	doc.db_set("user", user.name)
	if not email_ok:
		frappe.msgprint(
			_(
				"Login {0} created, but no outgoing email account is set up, so no welcome email was sent. "
				"Set a password from the User record and share it with them."
			).format(frappe.bold(user.name)),
			indicator="orange",
		)
	return user.name


def build_portal_context(context, title: str):
	"""Common context for the parent / student portal pages: login check, child switcher, selected child."""
	from edu_sphere.utils.permissions import get_portal_students, is_staff

	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=" + frappe.local.request.path
		raise frappe.Redirect
	student_names = get_portal_students()
	if not student_names and not is_staff():
		frappe.throw(
			_("Your login is not linked to a student. Please contact the school office."),
			frappe.PermissionError,
		)
	students = frappe.get_all(
		"Student",
		filters={"name": ("in", student_names or [""])},
		fields=["name", "student_name", "class_section", "school_class", "roll_number", "image", "status"],
		order_by="student_name",
	)
	selected = frappe.form_dict.get("student")
	if selected not in student_names:
		selected = students[0].name if students else None
	context.no_cache = 1
	context.show_sidebar = True
	context.title = title
	context.students = students
	context.student = next((s for s in students if s.name == selected), None)
	context.school = frappe.get_cached_doc("School Settings")
	return context
