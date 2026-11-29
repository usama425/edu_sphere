from urllib.parse import urlencode

import frappe
from frappe import _

from edu_sphere.utils.portal import build_portal_context

no_cache = 1


def get_context(context):
	build_portal_context(context, _("Results"))
	if not context.student:
		return context
	cards = frappe.get_all(
		"Grade Card",
		filters={"student": context.student.name, "docstatus": 1},
		fields=[
			"name",
			"exam",
			"academic_term",
			"percentage",
			"overall_grade",
			"gpa",
			"result",
			"rank",
			"section_strength",
			"attendance_percent",
		],
		order_by="creation desc",
	)
	for card in cards:
		card.exam_name = frappe.db.get_value("Exam", card.exam, "exam_name")
		card.subjects = frappe.get_all(
			"Grade Card Subject",
			filters={"parent": card.name, "parenttype": "Grade Card"},
			fields=["subject", "max_marks", "marks_obtained", "grade", "result", "class_highest"],
			order_by="idx",
		)
		card.pdf = "/api/method/frappe.utils.print_format.download_pdf?" + urlencode(
			{"doctype": "Grade Card", "name": card.name, "format": "EduSphere Report Card"}
		)
	context.cards = cards
	return context
