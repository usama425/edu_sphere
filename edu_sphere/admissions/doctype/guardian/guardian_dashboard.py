from frappe import _


def get_data():
	return {
		"fieldname": "guardian",
		"transactions": [{"label": _("Admissions"), "items": ["Admission Application"]}],
	}
