from frappe import _


def get_data():
	return {
		"fieldname": "class_section",
		"transactions": [
			{"label": _("People"), "items": ["Student"]},
			{"label": _("Academics"), "items": ["Timetable", "Attendance Register"]},
			{"label": _("Examinations"), "items": ["Marks Entry", "Grade Card"]},
		],
	}
