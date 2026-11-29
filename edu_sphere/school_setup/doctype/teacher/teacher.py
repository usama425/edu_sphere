# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, validate_email_address


class Teacher(Document):
	def validate(self):
		self.teacher_name = " ".join((self.teacher_name or "").split())
		self.email = validate_email_address((self.email or "").strip(), throw=True)
		if cint(self.max_periods_per_week) < 0:
			frappe.throw(_("Max periods cannot be negative."))

	def on_update(self):
		if self.user and self.has_value_changed("teacher_name"):
			first, _sep, last = self.teacher_name.partition(" ")
			frappe.db.set_value("User", self.user, {"first_name": first, "last_name": last})

	@frappe.whitelist()
	def create_user(self):
		"""Desk login with the Teacher role, so the teacher can mark attendance and enter marks."""
		self.check_permission("write")
		if self.user:
			frappe.throw(_("Already linked to user {0}.").format(self.user))
		if frappe.db.exists("User", self.email):
			user = frappe.get_doc("User", self.email)
		else:
			from edu_sphere.utils.notify import can_send_email

			first, _sep, last = self.teacher_name.partition(" ")
			user = frappe.get_doc(
				{
					"doctype": "User",
					"email": self.email,
					"first_name": first,
					"last_name": last,
					"user_type": "System User",
					"send_welcome_email": int(can_send_email()),
				}
			).insert(ignore_permissions=True)
		user.add_roles("Teacher")
		self.db_set("user", user.name)
		return user.name
