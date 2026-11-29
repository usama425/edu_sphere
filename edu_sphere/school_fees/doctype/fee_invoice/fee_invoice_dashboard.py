from frappe import _


def get_data():
	return {"fieldname": "fee_invoice", "transactions": [{"label": _("Payments"), "items": ["Fee Payment"]}]}
