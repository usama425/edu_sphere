# Copyright (c) 2026, Usama Abdullah and contributors
# See license.txt

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from edu_sphere.tests.factories import make_section, make_student
from edu_sphere.utils.attendance import get_percent


class TestAttendanceRegister(FrappeTestCase):
	def setUp(self):
		frappe.db.set_single_value("School Settings", "notify_guardian_on_absence", 0)
		self.section = make_section("ATT")
		self.alice = make_student("Alice", self.section)
		self.bob = make_student("Bob", self.section)

	def tearDown(self):
		frappe.db.rollback()

	def register(self, date=None):
		doc = frappe.new_doc("Attendance Register")
		doc.class_section = self.section
		doc.attendance_date = date or nowdate()
		doc.get_students()
		return doc

	def test_get_students_and_leave_premarked(self):
		frappe.get_doc(
			{
				"doctype": "Student Leave Application",
				"student": self.bob,
				"from_date": nowdate(),
				"to_date": nowdate(),
				"reason": "Fever",
			}
		).insert().approve()
		doc = self.register()
		statuses = {r.student: r.status for r in doc.entries}
		self.assertEqual(statuses[self.alice], "Present")
		self.assertEqual(statuses[self.bob], "Leave")

	def test_one_register_per_section_per_day_and_percent(self):
		doc = self.register(add_days(nowdate(), -1))
		for row in doc.entries:
			row.status = "Absent" if row.student == self.bob else "Present"
		doc.insert()
		doc.submit()
		self.assertEqual((doc.present_count, doc.absent_count), (1, 1))
		with self.assertRaises(frappe.ValidationError):
			self.register(add_days(nowdate(), -1)).insert()
		self.assertEqual(get_percent(self.alice), 100.0)
		self.assertEqual(get_percent(self.bob), 0.0)

	def test_future_date_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.register(add_days(nowdate(), 1)).insert()
