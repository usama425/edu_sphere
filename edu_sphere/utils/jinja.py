import frappe
from frappe.utils import flt, money_in_words


def get_school_settings():
	return frappe.get_cached_doc("School Settings")


def amount_in_words(amount, currency=None):
	currency = (
		currency or frappe.get_cached_doc("School Settings").currency or frappe.db.get_default("currency")
	)
	try:
		return money_in_words(flt(amount), currency)
	except Exception:
		return ""
