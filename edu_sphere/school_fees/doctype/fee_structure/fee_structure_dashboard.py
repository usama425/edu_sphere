from frappe import _


def get_data():
	return {"fieldname": "fee_structure", "transactions": [{"label": _("Billing"), "items": ["Fee Invoice"]}]}
