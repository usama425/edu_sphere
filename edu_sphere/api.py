"""Public admission endpoints and parent-portal endpoints."""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, getdate, nowdate

from edu_sphere.utils.permissions import get_guardian_for_user, get_portal_students, require_portal_student

APPLICATION_FIELDS = (
	"academic_year",
	"applying_for",
	"first_name",
	"last_name",
	"date_of_birth",
	"gender",
	"previous_school",
	"previous_class",
	"previous_percentage",
	"guardian_name",
	"guardian_relation",
	"guardian_email",
	"guardian_mobile",
	"address",
	"birth_certificate",
	"photo",
	"previous_report_card",
)


# ---------------------------------------------------------------- public admissions
@frappe.whitelist(allow_guest=True)
def get_admission_options() -> dict:
	settings = frappe.get_cached_doc("School Settings")
	years = frappe.get_all(
		"Academic Year",
		filters={"end_date": (">=", nowdate())},
		fields=["name"],
		order_by="start_date asc",
		pluck="name",
	)
	return {
		"open": cint(settings.admissions_open),
		"years": years,
		"classes": frappe.get_all(
			"School Class", fields=["name"], order_by="level asc, name asc", pluck="name"
		),
		"instructions": settings.admission_instructions,
		"school_name": settings.school_name,
	}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=10, seconds=60 * 60)
def submit_application(**kwargs) -> dict:
	"""Online admission form. Guests may apply; uploads go through /api/method/upload_file first."""
	if not cint(frappe.db.get_single_value("School Settings", "admissions_open")):
		frappe.throw(_("Online admissions are closed at the moment."))
	if kwargs.get("website"):  # honeypot field: bots fill every input
		frappe.throw(_("Invalid submission."))
	data = {k: kwargs.get(k) for k in APPLICATION_FIELDS if kwargs.get(k) not in (None, "")}
	for required in (
		"academic_year",
		"applying_for",
		"first_name",
		"date_of_birth",
		"gender",
		"guardian_name",
		"guardian_email",
		"guardian_mobile",
	):
		if not data.get(required):
			frappe.throw(_("{0} is required.").format(frappe.unscrub(required)))
	if data["academic_year"] not in get_admission_options()["years"]:
		frappe.throw(_("Applications are not open for {0}.").format(data["academic_year"]))
	for field in ("birth_certificate", "photo", "previous_report_card"):
		# only files this visitor just uploaded, so nobody can attach someone else's file by guessing its URL
		if data.get(field) and not frappe.db.exists(
			"File",
			{"file_url": data[field], "owner": frappe.session.user, "attached_to_name": ("is", "not set")},
		):
			data.pop(field)

	from edu_sphere.admissions.doctype.admission_application.admission_application import submit_online

	doc = submit_online(data)
	return {"application": doc.name, "applicant_name": doc.applicant_name}


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=30, seconds=60 * 60)
def get_application_status(application: str, email: str) -> dict:
	"""Track an application with its number and the guardian email used to apply."""
	name = (application or "").strip().upper()
	row = frappe.db.get_value(
		"Admission Application",
		name,
		[
			"name",
			"applicant_name",
			"applying_for",
			"academic_year",
			"status",
			"interview_datetime",
			"guardian_email",
		],
		as_dict=True,
	)
	if not row or (row.guardian_email or "").lower() != (email or "").strip().lower():
		frappe.throw(_("No application found with that number and email."))
	row.pop("guardian_email")
	return row


# ---------------------------------------------------------------- parent portal
@frappe.whitelist(methods=["POST"])
def submit_leave_request(student: str, from_date, to_date, reason: str, attachment=None) -> str:
	require_portal_student(student)
	if not get_guardian_for_user() and not frappe.db.exists(
		"Student", {"name": student, "user": frappe.session.user}
	):
		frappe.throw(_("Only guardians can request leave."), frappe.PermissionError)
	if getdate(from_date) < getdate(nowdate()):
		frappe.throw(_("Leave can only be requested for today or later."))
	doc = frappe.get_doc(
		{
			"doctype": "Student Leave Application",
			"student": student,
			"from_date": from_date,
			"to_date": to_date,
			"reason": frappe.utils.escape_html((reason or "").strip()),
			"attachment": attachment,
		}
	)
	doc.insert(ignore_permissions=True)
	teacher = frappe.db.get_value("Class Section", doc.class_section, "class_teacher")
	user = frappe.db.get_value("Teacher", teacher, "user") if teacher else None
	if user:
		from edu_sphere.utils.notify import notify_users

		notify_users(
			[user], _("Leave request: {0}").format(doc.student_name), doc.reason, doc.doctype, doc.name
		)
	return doc.name


@frappe.whitelist()
def get_my_students() -> list[dict]:
	students = get_portal_students()
	return frappe.get_all(
		"Student",
		filters={"name": ("in", students or [""])},
		fields=["name", "student_name", "class_section", "school_class", "roll_number", "image", "status"],
		order_by="student_name",
	)
