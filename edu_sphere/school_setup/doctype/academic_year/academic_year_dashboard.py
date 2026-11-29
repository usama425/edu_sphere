from frappe import _


def get_data():
	return {
		"fieldname": "academic_year",
		"transactions": [
			{"label": _("Calendar"), "items": ["Academic Term", "Class Section"]},
			{"label": _("Admissions and Fees"), "items": ["Admission Application", "Fee Structure"]},
		],
	}
