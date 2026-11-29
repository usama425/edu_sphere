# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate, validate_email_address

from edu_sphere.utils.calculations import age_on
from edu_sphere.utils.notify import send_email

# Statuses the guardian is told about by email
NOTIFY_STATUSES = ("Submitted", "Interview Scheduled", "Approved", "Rejected", "Enrolled")
CLOSED = ("Rejected", "Enrolled", "Withdrawn")


class AdmissionApplication(Document):
	def validate(self):
		self.first_name = (self.first_name or "").strip()
		self.last_name = (self.last_name or "").strip()
		self.applicant_name = " ".join(p for p in (self.first_name, self.last_name) if p)
		self.guardian_email = validate_email_address((self.guardian_email or "").strip(), throw=True)
		if getdate(self.date_of_birth) >= getdate(nowdate()) or age_on(self.date_of_birth, nowdate()) < 2:
			frappe.throw(_("Please check the applicant's date of birth."))
		self.validate_section()
		self.check_duplicate()
		if self.has_value_changed("status") and self.status in ("Approved", "Rejected"):
			self.reviewed_by = frappe.session.user
			self.decision_date = nowdate()

	def validate_section(self):
		if not self.class_section:
			return
		school_class, year = frappe.db.get_value(
			"Class Section", self.class_section, ["school_class", "academic_year"]
		)
		if school_class != self.applying_for or year != self.academic_year:
			frappe.throw(
				_("Section {0} is not a {1} section for {2}.").format(
					self.class_section, self.applying_for, self.academic_year
				)
			)

	def check_duplicate(self):
		duplicate = frappe.db.get_value(
			"Admission Application",
			{
				"name": ("!=", self.name),
				"first_name": self.first_name,
				"date_of_birth": self.date_of_birth,
				"academic_year": self.academic_year,
				"status": ("not in", ("Rejected", "Withdrawn")),
			},
		)
		if duplicate:
			frappe.msgprint(
				_("A similar application already exists: {0}").format(duplicate),
				indicator="orange",
				alert=True,
			)

	def on_update(self):
		if not self.has_value_changed("status"):
			return
		if self.status == "Enrolled" and not self.student:
			self.enroll()
		if self.status in NOTIFY_STATUSES:
			self.notify_guardian()

	def enroll(self):
		"""Create (or reuse) the Guardian and create the Student."""
		if not self.class_section:
			frappe.throw(_("Assign a class section before enrolling."))
		guardian = frappe.db.get_value("Guardian", {"email": self.guardian_email}, "name")
		if not guardian:
			guardian = (
				frappe.get_doc(
					{
						"doctype": "Guardian",
						"guardian_name": self.guardian_name,
						"email": self.guardian_email,
						"mobile_no": self.guardian_mobile,
						"address": self.address,
					}
				)
				.insert(ignore_permissions=True)
				.name
			)
		student = frappe.get_doc(
			{
				"doctype": "Student",
				"first_name": self.first_name,
				"last_name": self.last_name,
				"date_of_birth": self.date_of_birth,
				"gender": self.gender,
				"class_section": self.class_section,
				"admission_date": nowdate(),
				"admission_application": self.name,
				"previous_school": self.previous_school,
				"address": self.address,
				"image": self.photo,
				"guardians": [
					{"guardian": guardian, "relation": self.guardian_relation or "Guardian", "is_primary": 1}
				],
			}
		).insert(ignore_permissions=True)
		self.db_set({"student": student.name, "guardian": guardian})
		frappe.msgprint(
			_("Student {0} enrolled in {1}.").format(frappe.bold(student.name), self.class_section),
			alert=True,
			indicator="green",
		)

	def notify_guardian(self):
		school = frappe.get_cached_doc("School Settings")
		send_email(
			[self.guardian_email],
			_("Admission application {0}: {1}").format(self.name, _(self.status)),
			"admission_status",
			{
				"doc": self,
				"school_name": school.school_name,
				"status_link": frappe.utils.get_url(f"/admission-status?application={self.name}"),
			},
			reference=(self.doctype, self.name),
		)


def submit_online(data: dict) -> "AdmissionApplication":
	"""Create an application from the public form and move it straight to Submitted.

	The workflow only allows staff to submit, so the guest application is inserted as Draft and the state is
	set directly (the same thing an Admissions Officer's "Submit" action does).
	"""
	doc = frappe.get_doc({"doctype": "Admission Application", **data, "source": "Online", "status": "Draft"})
	doc.flags.ignore_permissions = True
	doc.insert()
	doc.db_set("status", "Submitted")
	doc.notify_guardian()
	return doc
