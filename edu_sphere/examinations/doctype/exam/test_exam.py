# Copyright (c) 2026, Usama Abdullah and contributors
# See license.txt

import frappe
from frappe.tests.utils import FrappeTestCase

from edu_sphere.tests.factories import make_class, make_section, make_student, make_year


class TestExamResults(FrappeTestCase):
	def setUp(self):
		frappe.db.set_single_value("School Settings", "pass_percent", 40)
		frappe.db.set_single_value("School Settings", "rank_method", "Standard (1, 2, 2, 4)")
		_year, term = make_year()
		school_class = make_class()
		self.section = make_section("EX", school_class)
		self.students = {n: make_student(n, self.section) for n in ("Ann", "Ben", "Cat", "Dan")}
		self.exam = frappe.get_doc(
			{
				"doctype": "Exam",
				"exam_name": "_Test Mid Term",
				"academic_term": term,
				"schedule": [
					{
						"school_class": school_class,
						"subject": "Mathematics",
						"max_marks": 100,
						"pass_marks": 40,
					},
					{"school_class": school_class, "subject": "English", "max_marks": 50, "pass_marks": 20},
				],
			}
		).insert()

	def tearDown(self):
		frappe.db.rollback()

	def fill(self, subject, marks):
		entry = frappe.get_doc(
			"Marks Entry", {"exam": self.exam.name, "class_section": self.section, "subject": subject}
		)
		for row in entry.marks:
			name = next(k for k, v in self.students.items() if v == row.student)
			value = marks[name]
			row.is_absent = 1 if value is None else 0
			row.marks_obtained = value or 0
		entry.save()
		entry.submit()

	def test_marks_to_ranked_report_cards(self):
		self.assertEqual(self.exam.create_marks_entries(), 2)
		self.fill("Mathematics", {"Ann": 90, "Ben": 70, "Cat": 70, "Dan": 30})
		self.fill("English", {"Ann": 45, "Ben": 35, "Cat": 35, "Dan": None})

		result = self.exam.generate_grade_cards()
		self.assertEqual(result["created"], 4)

		card = lambda n: frappe.get_doc("Grade Card", {"student": self.students[n], "exam": self.exam.name})  # noqa: E731
		ann, ben, cat, dan = card("Ann"), card("Ben"), card("Cat"), card("Dan")
		self.assertEqual(ann.total_marks, 135)
		self.assertEqual(ann.percentage, 90)
		self.assertEqual((ann.rank, ben.rank, cat.rank, dan.rank), (1, 2, 2, 4))
		self.assertEqual(ann.result, "Pass")
		self.assertEqual(dan.result, "Fail")  # failed maths and absent in English
		self.assertEqual(next(s for s in ann.subjects if s.subject == "Mathematics").class_highest, 90)

		self.assertEqual(self.exam.publish_results(), 4)
		self.assertEqual(frappe.db.get_value("Exam", self.exam.name, "status"), "Results Published")
		self.assertEqual(card("Ann").docstatus, 1)

	def test_marks_cannot_exceed_maximum(self):
		self.exam.create_marks_entries()
		entry = frappe.get_doc(
			"Marks Entry", {"exam": self.exam.name, "class_section": self.section, "subject": "English"}
		)
		entry.marks[0].marks_obtained = 51
		with self.assertRaises(frappe.ValidationError):
			entry.save()
