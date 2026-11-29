app_name = "edu_sphere"
app_title = "EduSphere"
app_publisher = "Usama Abdullah"
app_description = "School and academy management: online admissions with approval workflow, classes, timetables with clash checking, attendance, exams and bulk PDF report cards, fees and a parent portal"
app_email = "uabdullah425@gmail.com"
app_license = "MIT"
required_apps = ["frappe"]

add_to_apps_screen = [
	{
		"name": "edu_sphere",
		"logo": "/assets/edu_sphere/images/edusphere-logo.svg",
		"title": "EduSphere",
		"route": "/desk/edusphere",
		"has_permission": "edu_sphere.utils.permissions.has_app_permission",
	}
]

# Assets
app_include_css = "/assets/edu_sphere/css/edu_sphere.css"
app_include_js = "/assets/edu_sphere/js/edu_sphere.js"
web_include_css = "/assets/edu_sphere/css/edu_sphere_portal.css"

# Installation
after_install = "edu_sphere.install.after_install"
after_migrate = "edu_sphere.install.after_migrate"
before_uninstall = "edu_sphere.install.before_uninstall"
before_tests = "edu_sphere.install.before_tests"

# Parent / student portal
portal_menu_items = [
	{"title": "My Children", "route": "/parent", "role": "Guardian"},
	{"title": "Attendance", "route": "/student-attendance", "role": "Guardian"},
	{"title": "Results", "route": "/student-results", "role": "Guardian"},
	{"title": "Fees", "route": "/student-fees", "role": "Guardian"},
	{"title": "Leave Request", "route": "/leave-request", "role": "Guardian"},
	{"title": "My Dashboard", "route": "/parent", "role": "Student"},
	{"title": "Attendance", "route": "/student-attendance", "role": "Student"},
	{"title": "Results", "route": "/student-results", "role": "Student"},
]
role_home_page = {"Guardian": "parent", "Student": "parent"}

# Guardians and students only ever see their own family's records
permission_query_conditions = {
	"Student": "edu_sphere.utils.permissions.student_query",
	"Guardian": "edu_sphere.utils.permissions.guardian_query",
	"Grade Card": "edu_sphere.utils.permissions.grade_card_query",
	"Fee Invoice": "edu_sphere.utils.permissions.fee_invoice_query",
	"Fee Payment": "edu_sphere.utils.permissions.fee_payment_query",
	"Student Leave Application": "edu_sphere.utils.permissions.leave_query",
	"Timetable": "edu_sphere.utils.permissions.timetable_query",
	"Marks Entry": "edu_sphere.utils.permissions.marks_entry_query",
}

has_permission = {
	"Student": "edu_sphere.utils.permissions.has_student_permission",
	"Guardian": "edu_sphere.utils.permissions.has_guardian_permission",
	"Grade Card": "edu_sphere.utils.permissions.has_student_doc_permission",
	"Fee Invoice": "edu_sphere.utils.permissions.has_student_doc_permission",
	"Fee Payment": "edu_sphere.utils.permissions.has_student_doc_permission",
	"Student Leave Application": "edu_sphere.utils.permissions.has_student_doc_permission",
	"Timetable": "edu_sphere.utils.permissions.has_timetable_permission",
}

doc_events = {
	"User": {
		"on_trash": "edu_sphere.utils.permissions.unlink_user_on_delete",
	},
}

scheduler_events = {
	"daily": [
		"edu_sphere.tasks.update_fee_invoice_status",
		"edu_sphere.tasks.apply_late_fees",
		"edu_sphere.tasks.auto_generate_fee_invoices",
		"edu_sphere.tasks.send_fee_reminders",
	],
	"weekly": [
		"edu_sphere.tasks.send_low_attendance_alerts",
	],
}

jinja = {
	"methods": [
		"edu_sphere.utils.jinja.get_school_settings",
		"edu_sphere.utils.jinja.amount_in_words",
	],
}
