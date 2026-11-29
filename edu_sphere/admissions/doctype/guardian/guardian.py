# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import validate_email_address


class Guardian(Document):
	def validate(self):
		self.guardian_name = " ".join((self.guardian_name or "").split())
		if self.email:
			self.email = validate_email_address(self.email.strip(), throw=True)
			duplicate = frappe.db.get_value("Guardian", {"email": self.email, "name": ("!=", self.name)})
			if duplicate:
				frappe.throw(_("Guardian {0} already uses this email.").format(duplicate))

	def on_update(self):
		if self.user and self.has_value_changed("guardian_name"):
			first, _sep, last = self.guardian_name.partition(" ")
			frappe.db.set_value("User", self.user, {"first_name": first, "last_name": last})

	@frappe.whitelist()
	def invite_to_portal(self):
		frappe.has_permission("Guardian", "write", self.name, throw=True)
		from edu_sphere.utils.portal import invite_portal_user

		return invite_portal_user(self, "Guardian", self.guardian_name, self.email)

	@frappe.whitelist()
	def get_children(self):
		return frappe.get_all(
			"Student Guardian",
			filters={"guardian": self.name, "parenttype": "Student"},
			fields=["parent as student", "relation"],
		)
