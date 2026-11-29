# Copyright (c) 2026, Usama Abdullah and contributors
# See license.txt

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from edu_sphere.tests.factories import make_class, make_section, make_student, make_year


class TestFees(FrappeTestCase):
	def setUp(self):
		year, _term = make_year()
		school_class = make_class()
		self.section = make_section("FEE", school_class)
		self.full = make_student("Fiona", self.section)
		self.scholar = make_student("Sam", self.section, concession=50)
		self.structure = frappe.get_doc(
			{
				"doctype": "Fee Structure",
				"structure_name": "_Test Monthly",
				"academic_year": year,
				"school_class": school_class,
				"frequency": "Monthly",
				"components": [
					{"fee_category": "Tuition Fee", "amount": 10000},
					{"fee_category": "Transport Fee", "amount": 2000},
				],
			}
		).insert()

	def tearDown(self):
		frappe.db.rollback()

	def test_generate_invoices_with_concession_and_no_duplicates(self):
		result = self.structure.generate_invoices(period_start=nowdate(), class_sections=[self.section])
		self.assertEqual(result["created"], 2)
		again = self.structure.generate_invoices(period_start=nowdate(), class_sections=[self.section])
		self.assertEqual((again["created"], again["skipped"]), (0, 2))

		scholar_inv = frappe.get_doc(
			"Fee Invoice", {"student": self.scholar, "fee_structure": self.structure.name}
		)
		self.assertEqual(scholar_inv.grand_total, 12000 - 5000)  # concession only on tuition
		self.assertEqual(scholar_inv.status, "Unpaid")

	def test_payment_allocation_updates_invoices(self):
		self.structure.generate_invoices(
			period_start=add_days(nowdate(), -40),
			posting_date=add_days(nowdate(), -40),
			due_date=add_days(nowdate(), -30),
			class_sections=[self.section],
		)
		self.structure.generate_invoices(period_start=nowdate(), class_sections=[self.section])
		old, new = frappe.get_all(
			"Fee Invoice",
			filters={"student": self.full, "docstatus": 1},
			pluck="name",
			order_by="due_date asc",
		)
		pay = frappe.get_doc(
			{"doctype": "Fee Payment", "student": self.full, "paid_amount": 15000, "mode_of_payment": "Cash"}
		)
		pay.allocate()
		self.assertEqual(
			[(a.fee_invoice, a.allocated_amount) for a in pay.allocations], [(old, 12000), (new, 3000)]
		)
		pay.insert()
		pay.submit()
		self.assertEqual(
			frappe.db.get_value("Fee Invoice", old, ["outstanding_amount", "status"]), (0, "Paid")
		)
		self.assertEqual(
			frappe.db.get_value("Fee Invoice", new, ["outstanding_amount", "status"]), (9000, "Partly Paid")
		)

		pay.cancel()
		self.assertEqual(frappe.db.get_value("Fee Invoice", old, "status"), "Overdue")

	def test_invoice_with_payment_cannot_be_cancelled(self):
		self.structure.generate_invoices(period_start=nowdate(), class_sections=[self.section])
		inv = frappe.get_doc("Fee Invoice", {"student": self.full, "fee_structure": self.structure.name})
		pay = frappe.get_doc(
			{
				"doctype": "Fee Payment",
				"student": self.full,
				"paid_amount": 1000,
				"mode_of_payment": "Cash",
				"allocations": [{"fee_invoice": inv.name, "allocated_amount": 1000}],
			}
		).insert()
		pay.submit()
		with self.assertRaises(frappe.ValidationError):
			inv.reload()
			inv.cancel()
