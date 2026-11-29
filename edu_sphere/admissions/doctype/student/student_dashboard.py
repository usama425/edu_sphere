from frappe import _


def get_data():
	return {
		"fieldname": "student",
		"transactions": [
			{"label": _("Academics"), "items": ["Grade Card", "Student Leave Application"]},
			{"label": _("Fees"), "items": ["Fee Invoice", "Fee Payment"]},
		],
	}
