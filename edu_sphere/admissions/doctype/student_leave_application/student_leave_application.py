# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, getdate

APPROVER_ROLES = {"System Manager", "School Admin", "Principal", "Teacher"}


class StudentLeaveApplication(Document):
	def validate(self):
		if getdate(self.to_date) < getdate(self.from_date):
			frappe.throw(_("To date cannot be before From date."))
		self.total_days = date_diff(self.to_date, self.from_date) + 1
		overlap = frappe.db.get_value(
			"Student Leave Application",
			{
				"student": self.student,
				"name": ("!=", self.name),
				"status": ("!=", "Rejected"),
				"from_date": ("<=", self.to_date),
				"to_date": (">=", self.from_date),
			},
		)
		if overlap:
			frappe.throw(_("Leave {0} already covers some of these dates.").format(overlap))
		if self.has_value_changed("status") and not self.is_new() and not self.flags.from_action:
			frappe.throw(_("Use the Approve / Reject buttons to change the status."))

	def _decide(self, status):
		if not (set(frappe.get_roles()) & APPROVER_ROLES):
			frappe.throw(_("Only teachers and school admins can decide on leave."), frappe.PermissionError)
		if self.status != "Open":
			frappe.throw(_("This leave request is already {0}.").format(_(self.status)))
		self.status = status
		self.approved_by = frappe.session.user
		self.flags.from_action = True
		self.save()
		from edu_sphere.utils.notify import guardian_emails, send_email

		send_email(
			guardian_emails(self.student),
			_("Leave request for {0}: {1}").format(self.student_name, _(status)),
			"leave_decision",
			{"doc": self},
			reference=(self.doctype, self.name),
		)

	@frappe.whitelist()
	def approve(self):
		self._decide("Approved")

	@frappe.whitelist()
	def reject(self):
		self._decide("Rejected")


def approved_leave_for(student: str, on_date) -> str | None:
	return frappe.db.get_value(
		"Student Leave Application",
		{"student": student, "status": "Approved", "from_date": ("<=", on_date), "to_date": (">=", on_date)},
		"name",
	)
