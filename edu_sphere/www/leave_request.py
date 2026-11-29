import frappe
from frappe import _

from edu_sphere.utils.portal import build_portal_context

no_cache = 1


def get_context(context):
	build_portal_context(context, _("Leave Request"))
	if context.student:
		context.leaves = frappe.get_all(
			"Student Leave Application",
			filters={"student": context.student.name},
			fields=["name", "from_date", "to_date", "total_days", "reason", "status"],
			order_by="from_date desc",
			limit=30,
		)
	return context
