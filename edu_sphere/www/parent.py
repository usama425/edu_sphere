import frappe
from frappe import _

from edu_sphere.utils.attendance import term_percent
from edu_sphere.utils.fees import outstanding_invoices
from edu_sphere.utils.portal import build_portal_context
from edu_sphere.utils.settings import setting_float

no_cache = 1


def get_context(context):
	build_portal_context(context, _("My Children"))
	minimum = setting_float("min_attendance_percent", 75)
	cards = []
	for s in context.students:
		invoices = outstanding_invoices(s.name)
		latest = frappe.get_all(
			"Grade Card",
			filters={"student": s.name, "docstatus": 1},
			fields=["name", "exam", "percentage", "overall_grade", "result", "rank", "section_strength"],
			order_by="creation desc",
			limit=1,
		)
		attendance = term_percent(s.name)
		cards.append(
			{
				"student": s,
				"attendance": attendance,
				"attendance_low": attendance < minimum,
				"outstanding": sum(i.outstanding_amount for i in invoices),
				"overdue": sum(1 for i in invoices if i.status == "Overdue"),
				"latest": latest[0] if latest else None,
				"exam_name": frappe.db.get_value("Exam", latest[0].exam, "exam_name") if latest else None,
				"open_leave": frappe.db.count(
					"Student Leave Application", {"student": s.name, "status": "Open"}
				),
			}
		)
	context.cards = cards
	context.minimum = minimum
	return context
