"""Pure-logic tests (no database)."""

from datetime import timedelta

from frappe.tests.utils import FrappeTestCase

from edu_sphere.utils.calculations import (
	age_on,
	allocate_oldest_first,
	attendance_percent,
	billing_period,
	concession_amount,
	find_clashes,
	gpa,
	grade_for,
	invoice_status,
	late_fee_due,
	overlaps,
	percentage,
	rank,
	to_minutes,
)

SCALE = [
	{"grade": "A", "min_percent": 80, "grade_point": 4.0},
	{"grade": "B", "min_percent": 65, "grade_point": 3.0},
	{"grade": "C", "min_percent": 50, "grade_point": 2.0},
	{"grade": "F", "min_percent": 0, "grade_point": 0.0, "is_fail": 1},
]


class TestGrading(FrappeTestCase):
	def test_grade_boundaries(self):
		self.assertEqual(grade_for(80, SCALE)["grade"], "A")
		self.assertEqual(grade_for(79.99, SCALE)["grade"], "B")
		self.assertEqual(grade_for(50, SCALE)["grade"], "C")
		self.assertEqual(grade_for(0, SCALE)["grade"], "F")
		self.assertIsNone(grade_for(50, []))

	def test_percentage_and_gpa(self):
		self.assertEqual(percentage(45, 60), 75)
		self.assertEqual(percentage(10, 0), 0)
		self.assertEqual(gpa([4.0, 3.0, 2.0]), 3.0)
		self.assertEqual(gpa([]), 0)

	def test_rank_standard_and_dense(self):
		scores = {"a": 91, "b": 85, "c": 85, "d": 70}
		self.assertEqual(rank(scores), {"a": 1, "b": 2, "c": 2, "d": 4})
		self.assertEqual(rank(scores, dense=True), {"a": 1, "b": 2, "c": 2, "d": 3})


class TestAttendance(FrappeTestCase):
	def test_leave_is_excluded_and_half_day_counts_half(self):
		counts = {"Present": 16, "Half Day": 2, "Absent": 2, "Leave": 5}
		self.assertEqual(attendance_percent(counts), 85.0)

	def test_late_policy(self):
		counts = {"Present": 8, "Late": 2}
		self.assertEqual(attendance_percent(counts, late_counts_as_present=True), 100.0)
		self.assertEqual(attendance_percent(counts, late_counts_as_present=False), 90.0)

	def test_no_working_days(self):
		self.assertEqual(attendance_percent({"Leave": 3}), 100.0)


class TestTimetable(FrappeTestCase):
	def test_time_parsing(self):
		self.assertEqual(to_minutes("08:45:00"), 525)
		self.assertEqual(to_minutes(timedelta(hours=9, minutes=30)), 570)

	def test_overlap_is_half_open(self):
		self.assertTrue(overlaps("08:00", "08:45", "08:30", "09:15"))
		self.assertFalse(overlaps("08:00", "08:45", "08:45", "09:30"))

	def test_teacher_and_room_clashes(self):
		slots = [
			{"day": "Monday", "start_time": "08:00", "end_time": "08:45", "teacher": "T1", "room": "R1"},
			{"day": "Monday", "start_time": "08:30", "end_time": "09:15", "teacher": "T1", "room": "R2"},
			{"day": "Tuesday", "start_time": "08:00", "end_time": "08:45", "teacher": "T1", "room": "R1"},
			{"day": "Monday", "start_time": "08:00", "end_time": "08:45", "teacher": "T2", "room": "R1"},
		]
		self.assertEqual(len(find_clashes(slots, "teacher")), 1)
		self.assertEqual(len(find_clashes(slots, "room")), 1)


class TestFees(FrappeTestCase):
	def test_billing_period_labels(self):
		label, start, end = billing_period("Monthly", "2026-04-01")
		self.assertEqual((label, str(start), str(end)), ("Apr 2026", "2026-04-01", "2026-04-30"))
		label, _start, end = billing_period("Quarterly", "2026-04-01")
		self.assertEqual((label, str(end)), ("Apr–Jun 2026", "2026-06-30"))
		self.assertEqual(billing_period("One-time", "2026-04-15")[0], "One-time")

	def test_concession(self):
		self.assertEqual(concession_amount(5000, 25, True), 1250)
		self.assertEqual(concession_amount(5000, 25, False), 0)

	def test_allocate_oldest_first(self):
		invoices = [
			{"name": "INV-2", "due_date": "2026-05-10", "outstanding_amount": 3000},
			{"name": "INV-1", "due_date": "2026-04-10", "outstanding_amount": 3000},
			{"name": "INV-3", "due_date": "2026-06-10", "outstanding_amount": 3000},
		]
		allocations, left = allocate_oldest_first(4500, invoices)
		self.assertEqual(
			allocations,
			[
				{"fee_invoice": "INV-1", "allocated_amount": 3000},
				{"fee_invoice": "INV-2", "allocated_amount": 1500},
			],
		)
		self.assertEqual(left, 0)
		self.assertEqual(allocate_oldest_first(10000, invoices)[1], 1000)

	def test_invoice_status(self):
		self.assertEqual(invoice_status(5000, 5000, "2026-05-10", "2026-05-01"), "Unpaid")
		self.assertEqual(invoice_status(5000, 2000, "2026-05-10", "2026-05-01"), "Partly Paid")
		self.assertEqual(invoice_status(5000, 2000, "2026-05-10", "2026-05-11"), "Overdue")
		self.assertEqual(invoice_status(5000, 0, "2026-05-10", "2026-06-01"), "Paid")
		self.assertEqual(invoice_status(5000, 5000, "2026-05-10", "2026-05-01", docstatus=2), "Cancelled")

	def test_late_fee_grace(self):
		self.assertFalse(late_fee_due("2026-05-10", "2026-05-15", 5))
		self.assertTrue(late_fee_due("2026-05-10", "2026-05-16", 5))


class TestStudents(FrappeTestCase):
	def test_age(self):
		self.assertEqual(age_on("2016-06-15", "2026-06-14"), 9)
		self.assertEqual(age_on("2016-06-15", "2026-06-15"), 10)
