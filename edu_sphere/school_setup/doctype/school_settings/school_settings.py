# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, getdate

from edu_sphere.utils.calculations import overlaps, to_minutes

VALID_DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}


class SchoolSettings(Document):
	def validate(self):
		self.validate_days()
		self.validate_periods()
		self.validate_calendar()
		for field in ("min_attendance_percent", "pass_percent"):
			if not 0 <= flt(self.get(field)) <= 100:
				frappe.throw(_("{0} must be between 0 and 100.").format(_(self.meta.get_label(field))))
		if cint(self.invoice_generation_day) and not 1 <= cint(self.invoice_generation_day) <= 28:
			frappe.throw(_("Generate On Day of Month must be between 1 and 28, so it exists in every month."))

	def validate_days(self):
		days = [d.strip().title() for d in (self.working_days or "").splitlines() if d.strip()]
		invalid = [d for d in days if d not in VALID_DAYS]
		if invalid:
			frappe.throw(_("Unknown working day(s): {0}").format(", ".join(invalid)))
		self.working_days = "\n".join(dict.fromkeys(days))

	def validate_periods(self):
		for p in self.periods:
			if to_minutes(p.end_time) <= to_minutes(p.start_time):
				frappe.throw(_("Period {0}: end time must be after start time.").format(p.period_name))
		for i, a in enumerate(self.periods):
			for b in self.periods[i + 1 :]:
				if overlaps(a.start_time, a.end_time, b.start_time, b.end_time):
					frappe.throw(_("Periods {0} and {1} overlap.").format(a.period_name, b.period_name))

	def validate_calendar(self):
		if self.current_academic_term and self.current_academic_year:
			year = frappe.db.get_value("Academic Term", self.current_academic_term, "academic_year")
			if year != self.current_academic_year:
				frappe.throw(
					_("Term {0} does not belong to academic year {1}.").format(
						self.current_academic_term, self.current_academic_year
					)
				)

	def get_working_days(self) -> list[str]:
		return [d for d in (self.working_days or "").splitlines() if d.strip()]


@frappe.whitelist()
def get_term_for_date(date) -> str | None:
	return frappe.db.get_value(
		"Academic Term", {"start_date": ("<=", getdate(date)), "end_date": (">=", getdate(date))}, "name"
	)
