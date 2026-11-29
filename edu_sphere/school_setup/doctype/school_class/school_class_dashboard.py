from frappe import _


def get_data():
	return {
		"fieldname": "school_class",
		"transactions": [
			{"label": _("Sections"), "items": ["Class Section", "Student"]},
			{"label": _("Fees"), "items": ["Fee Structure"]},
		],
		"non_standard_fieldnames": {"Admission Application": "applying_for"},
	}
