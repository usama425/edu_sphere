# Copyright (c) 2026, Usama Abdullah and contributors
# See license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from edu_sphere.tests.factories import make_section, make_teacher, make_year


def slot(day, start, end, subject, teacher=None, room=None):
	return {
		"day": day,
		"start_time": start,
		"end_time": end,
		"subject": subject,
		"teacher": teacher,
		"room": room,
	}


class TestTimetable(FrappeTestCase):
	def setUp(self):
		_year, self.term = make_year()
		self.section_a = make_section("A")
		self.section_b = make_section("B")
		self.teacher = make_teacher()

	def tearDown(self):
		frappe.db.rollback()

	def make(self, section, slots):
		return frappe.get_doc(
			{"doctype": "Timetable", "class_section": section, "academic_term": self.term, "slots": slots}
		).insert()

	def test_class_cannot_have_two_lessons_at_once(self):
		with self.assertRaises(frappe.ValidationError):
			self.make(
				self.section_a,
				[
					slot("Monday", "08:00", "08:45", "Mathematics"),
					slot("Monday", "08:30", "09:15", "English"),
				],
			)

	def test_teacher_clash_across_sections(self):
		self.make(self.section_a, [slot("Monday", "08:00", "08:45", "Mathematics", self.teacher, "R1")])
		with self.assertRaises(frappe.ValidationError):
			self.make(self.section_b, [slot("Monday", "08:00", "08:45", "Mathematics", self.teacher, "R2")])

	def test_room_clash_across_sections(self):
		self.make(self.section_a, [slot("Monday", "08:00", "08:45", "Mathematics", None, "lab 1")])
		with self.assertRaises(frappe.ValidationError):
			self.make(self.section_b, [slot("Monday", "08:15", "09:00", "English", None, "LAB 1")])

	def test_back_to_back_and_inactive_are_fine(self):
		self.make(self.section_a, [slot("Monday", "08:00", "08:45", "Mathematics", self.teacher)])
		tt = self.make(self.section_b, [slot("Monday", "08:45", "09:30", "Mathematics", self.teacher)])
		self.assertEqual(tt.clash_count, 0)
