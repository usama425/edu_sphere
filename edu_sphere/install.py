import frappe
from frappe import _

ROLES = {
	# role: desk access
	"School Admin": 1,
	"Principal": 1,
	"Admissions Officer": 1,
	"Teacher": 1,
	"School Accountant": 1,
	"Guardian": 0,
	"Student": 0,
}

SUBJECTS = [
	("English", "ENG", "#2563eb"),
	("Mathematics", "MATH", "#dc2626"),
	("Science", "SCI", "#16a34a"),
	("Social Studies", "SST", "#d97706"),
	("Computer Science", "CS", "#7c3aed"),
	("Art", "ART", "#db2777"),
	("Physical Education", "PE", "#0891b2"),
]

FEE_CATEGORIES = [
	# name, student concession applies
	("Tuition Fee", 1),
	("Admission Fee", 0),
	("Transport Fee", 0),
	("Examination Fee", 0),
	("Library Fee", 0),
	("Lab Fee", 0),
	("Late Fee", 0),
]

GRADING_SCALE = "Standard (A+ to F)"
GRADES = [
	# grade, from %, grade point, description, fail
	("A+", 90, 4.0, "Outstanding", 0),
	("A", 80, 3.7, "Excellent", 0),
	("B", 70, 3.0, "Very Good", 0),
	("C", 60, 2.5, "Good", 0),
	("D", 50, 2.0, "Satisfactory", 0),
	("E", 40, 1.0, "Pass", 0),
	("F", 0, 0.0, "Needs Improvement", 1),
]

PERIODS = [
	("Period 1", "08:00:00", "08:45:00", 0),
	("Period 2", "08:45:00", "09:30:00", 0),
	("Period 3", "09:30:00", "10:15:00", 0),
	("Break", "10:15:00", "10:35:00", 1),
	("Period 4", "10:35:00", "11:20:00", 0),
	("Period 5", "11:20:00", "12:05:00", 0),
	("Period 6", "12:05:00", "12:50:00", 0),
	("Period 7", "12:50:00", "13:35:00", 0),
]

# ---------------------------------------------------------------- admission workflow
WORKFLOW_NAME = "Admission Approval"
WORKFLOW_STATES = [
	# state, style, roles allowed to edit the application in that state (School Admin is added to every state)
	("Draft", "", ["Admissions Officer"]),
	("Submitted", "Info", ["Admissions Officer"]),
	("Under Review", "Warning", ["Admissions Officer", "Principal"]),
	("Interview Scheduled", "Primary", ["Admissions Officer", "Principal"]),
	# the Admissions Officer assigns the class section here before enrolling
	("Approved", "Success", ["Admissions Officer", "Principal"]),
	("Rejected", "Danger", ["Admissions Officer"]),
	("Enrolled", "Success", ["Admissions Officer"]),
	("Withdrawn", "Inverse", ["Admissions Officer"]),
]
WORKFLOW_TRANSITIONS = [
	# from, action, to, role, condition
	("Draft", "Submit", "Submitted", "Admissions Officer", None),
	("Submitted", "Start Review", "Under Review", "Admissions Officer", None),
	(
		"Under Review",
		"Schedule Interview",
		"Interview Scheduled",
		"Admissions Officer",
		"doc.interview_datetime",
	),
	("Under Review", "Approve", "Approved", "Principal", None),
	("Interview Scheduled", "Approve", "Approved", "Principal", None),
	("Under Review", "Reject", "Rejected", "Principal", None),
	("Interview Scheduled", "Reject", "Rejected", "Principal", None),
	("Approved", "Enroll", "Enrolled", "Admissions Officer", "doc.class_section"),
	("Submitted", "Withdraw", "Withdrawn", "Admissions Officer", None),
	("Under Review", "Withdraw", "Withdrawn", "Admissions Officer", None),
	("Interview Scheduled", "Withdraw", "Withdrawn", "Admissions Officer", None),
	("Approved", "Withdraw", "Withdrawn", "Admissions Officer", None),
]


def after_install():
	create_roles()
	create_masters()
	setup_settings()
	create_admission_workflow()
	frappe.db.commit()
	print(_("EduSphere installed. Open /desk/edusphere to get started."))


def after_migrate():
	create_roles()


def before_uninstall():
	# the workflow is not tied to a module, so remove it explicitly
	if frappe.db.exists("Workflow", WORKFLOW_NAME):
		frappe.delete_doc("Workflow", WORKFLOW_NAME, ignore_permissions=True, force=True)


def before_tests():
	frappe.clear_cache()
	after_install()


def create_roles():
	for role, desk_access in ROLES.items():
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)


def create_masters():
	for name, code, color in SUBJECTS:
		if not frappe.db.exists("Subject", name):
			frappe.get_doc(
				{"doctype": "Subject", "subject_name": name, "subject_code": code, "color": color}
			).insert(ignore_permissions=True)

	for name, concession in FEE_CATEGORIES:
		if not frappe.db.exists("Fee Category", name):
			frappe.get_doc(
				{"doctype": "Fee Category", "category_name": name, "concession_applicable": concession}
			).insert(ignore_permissions=True)

	if not frappe.db.exists("Grading Scale", GRADING_SCALE):
		frappe.get_doc(
			{
				"doctype": "Grading Scale",
				"scale_name": GRADING_SCALE,
				"intervals": [
					{"grade": g, "min_percent": p, "grade_point": gp, "description": d, "is_fail": f}
					for g, p, gp, d, f in GRADES
				],
			}
		).insert(ignore_permissions=True)


def setup_settings():
	settings = frappe.get_single("School Settings")
	for df in settings.meta.fields:
		if (
			df.default
			and df.fieldtype not in ("Table", "Section Break", "Column Break")
			and settings.get(df.fieldname) in (None, "")
		):
			settings.set(df.fieldname, df.default)
	if not settings.periods:
		for name, start, end, is_break in PERIODS:
			settings.append(
				"periods", {"period_name": name, "start_time": start, "end_time": end, "is_break": is_break}
			)
	if not settings.default_grading_scale:
		settings.default_grading_scale = GRADING_SCALE
	if not settings.currency:
		settings.currency = frappe.db.get_default("currency")
	settings.flags.ignore_mandatory = True
	settings.flags.ignore_permissions = True
	settings.save()


def create_admission_workflow():
	if frappe.db.exists("Workflow", WORKFLOW_NAME):
		return
	for state, style, _roles in WORKFLOW_STATES:
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc(
				{"doctype": "Workflow State", "workflow_state_name": state, "style": style}
			).insert(ignore_permissions=True)
	for _from, action, _to, _role, _cond in WORKFLOW_TRANSITIONS:
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)

	workflow = frappe.new_doc("Workflow")
	workflow.update(
		{
			"workflow_name": WORKFLOW_NAME,
			"document_type": "Admission Application",
			"workflow_state_field": "status",
			"is_active": 1,
			"send_email_alert": 0,
		}
	)
	for state, _style, roles in WORKFLOW_STATES:
		for role in [*roles, "School Admin"]:
			workflow.append("states", {"state": state, "doc_status": "0", "allow_edit": role})
	for from_state, action, to_state, role, condition in WORKFLOW_TRANSITIONS:
		for allowed in (role, "School Admin"):
			workflow.append(
				"transitions",
				{
					"state": from_state,
					"action": action,
					"next_state": to_state,
					"allowed": allowed,
					"allow_self_approval": 1,
					"condition": condition,
				},
			)
	workflow.flags.ignore_permissions = True
	workflow.insert()
