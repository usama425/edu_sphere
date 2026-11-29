from frappe import _


def get_data():
	return {
		"fieldname": "exam",
		"transactions": [{"label": _("Results"), "items": ["Marks Entry", "Grade Card"]}],
	}
