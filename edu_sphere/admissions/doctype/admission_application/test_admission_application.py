# Copyright (c) 2026, Usama Abdullah and contributors
# See license.txt

import frappe
from frappe.model.workflow import apply_workflow
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from edu_sphere.tests.factories import make_class, make_section, make_year


class TestAdmissionApplication(FrappeTestCase):
	def setUp(self):
		self.year, _term = make_year()
		self.school_class = make_class()
		self.section = make_section("ADM", self.school_class)

	def tearDown(self):
		frappe.db.rollback()

	def application(self, **kw):
		return frappe.get_doc(
			{
				"doctype": "Admission Application",
				"academic_year": self.year,
				"applying_for": self.school_class,
				"first_name": "Zara",
				"last_name": "Khan",
				"date_of_birth": add_days(nowdate(), -9 * 365),
				"gender": "Female",
				"guardian_name": "Imran Khan",
				"guardian_email": "imran.khan@example.com",
				"guardian_mobile": "03001234567",
				**kw,
			}
		).insert()

	def test_workflow_to_enrollment_creates_student_and_guardian(self):
		app = self.application()
		self.assertEqual(app.status, "Draft")
		for action in ("Submit", "Start Review", "Approve"):
			app = apply_workflow(app, action)
		self.assertEqual(app.status, "Approved")
		self.assertEqual(app.reviewed_by, frappe.session.user)

		app.class_section = self.section
		app.save()
		app = apply_workflow(app, "Enroll")
		app.reload()
		self.assertEqual(app.status, "Enrolled")
		student = frappe.get_doc("Student", app.student)
		self.assertEqual(student.student_name, "Zara Khan")
		self.assertEqual(student.class_section, self.section)
		self.assertEqual(student.guardians[0].guardian, app.guardian)
		self.assertTrue(student.guardians[0].is_primary)

	def test_online_submission(self):
		from edu_sphere.admissions.doctype.admission_application.admission_application import submit_online

		doc = submit_online(
			{
				"academic_year": self.year,
				"applying_for": self.school_class,
				"first_name": "Omar",
				"date_of_birth": add_days(nowdate(), -8 * 365),
				"gender": "Male",
				"guardian_name": "Sara",
				"guardian_email": "sara@example.com",
				"guardian_mobile": "0300",
			}
		)
		self.assertEqual(
			frappe.db.get_value("Admission Application", doc.name, ["status", "source"]),
			("Submitted", "Online"),
		)

	def test_section_must_match_class_and_year(self):
		other = make_section("OTH", make_class("_Test Grade 6"))
		with self.assertRaises(frappe.ValidationError):
			self.application(class_section=other)
