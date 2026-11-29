import frappe
from frappe import _

no_cache = 1


def get_context(context):
	from edu_sphere.api import get_admission_options

	context.options = get_admission_options()
	context.title = _("Apply for Admission")
	context.no_breadcrumbs = True
	return context
