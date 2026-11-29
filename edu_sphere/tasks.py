"""Scheduled jobs. Each record is handled and committed on its own so one failure never stops a run."""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, flt, get_url, getdate, nowdate

from edu_sphere.utils.calculations import invoice_status, late_fee_due
from edu_sphere.utils.notify import guardian_emails, notify_users, send_email
from edu_sphere.utils.settings import setting, setting_float, setting_int


def _run_safely(title, fn, *args):
	try:
		fn(*args)
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"EduSphere: {title}")


# ---------------------------------------------------------------- fees
def update_fee_invoice_status():
	today = nowdate()
	for inv in frappe.get_all(
		"Fee Invoice",
		filters={"docstatus": 1, "status": ("in", ("Unpaid", "Partly Paid")), "due_date": ("<", today)},
		fields=["name", "grand_total", "outstanding_amount", "due_date"],
	):
		frappe.db.set_value(
			"Fee Invoice",
			inv.name,
			"status",
			invoice_status(inv.grand_total, inv.outstanding_amount, inv.due_date, today),
			update_modified=False,
		)
	frappe.db.commit()


def apply_late_fees():
	amount = setting_float("late_fee_amount")
	if amount <= 0 or not frappe.db.exists("Fee Category", "Late Fee"):
		return
	grace = setting_int("late_fee_grace_days", 5)
	for inv in frappe.get_all(
		"Fee Invoice",
		filters={
			"docstatus": 1,
			"status": "Overdue",
			"is_late_fee": 0,
			"late_fee_invoice": ("is", "not set"),
		},
		fields=["name", "student", "due_date", "billing_period", "academic_year"],
	):
		if late_fee_due(inv.due_date, nowdate(), grace):
			_run_safely("late fee", _create_late_fee, inv, amount)


def _create_late_fee(inv, amount):
	late = frappe.get_doc(
		{
			"doctype": "Fee Invoice",
			"student": inv.student,
			"posting_date": nowdate(),
			"due_date": add_days(nowdate(), setting_int("fee_due_days", 10)),
			"billing_period": inv.billing_period,
			"academic_year": inv.academic_year,
			"is_late_fee": 1,
			"remarks": _("Late payment fee for {0}").format(inv.name),
			"items": [
				{
					"fee_category": "Late Fee",
					"description": _("Late fee: {0}").format(inv.name),
					"amount": amount,
				}
			],
		}
	)
	late.flags.ignore_permissions = True
	late.insert()
	late.submit()
	frappe.db.set_value("Fee Invoice", inv.name, "late_fee_invoice", late.name, update_modified=False)


def auto_generate_fee_invoices():
	"""On the configured day of the month, bill every active monthly fee structure of the current year."""
	if not setting_int("auto_generate_invoices") or getdate(nowdate()).day != setting_int(
		"invoice_generation_day", 1
	):
		return
	from edu_sphere.utils.fees import create_invoices

	year = setting("current_academic_year")
	filters = {"is_active": 1, "frequency": "Monthly"}
	if year:
		filters["academic_year"] = year
	for structure in frappe.get_all("Fee Structure", filters=filters, pluck="name"):
		_run_safely("auto invoices", create_invoices, structure, getdate(nowdate()).replace(day=1))


def send_fee_reminders():
	"""Remind guardians 3 days before the due date, on the due date, then weekly while overdue."""
	if not setting_int("send_fee_reminders", 1):
		return
	today = getdate(nowdate())
	school = frappe.get_cached_doc("School Settings")
	for inv in frappe.get_all(
		"Fee Invoice",
		filters={"docstatus": 1, "outstanding_amount": (">", 0)},
		fields=[
			"name",
			"student",
			"student_name",
			"due_date",
			"outstanding_amount",
			"billing_period",
			"status",
			"last_reminder_on",
		],
	):
		days = date_diff(inv.due_date, today)
		since_last = date_diff(today, inv.last_reminder_on) if inv.last_reminder_on else None
		due = days in (3, 0) or (days < 0 and (since_last is None or since_last >= 7))
		if not due or since_last == 0:
			continue
		_run_safely("fee reminder", _remind, inv, days, school)


def _remind(inv, days, school):
	sent = send_email(
		guardian_emails(inv.student, primary_only=True),
		_("Fee reminder: {0} ({1})").format(inv.student_name, inv.billing_period or inv.name),
		"fee_reminder",
		{
			"student_name": inv.student_name,
			"invoice": inv.name,
			"period": inv.billing_period,
			"amount": frappe.format(
				flt(inv.outstanding_amount), {"fieldtype": "Currency"}, currency=school.currency
			),
			"due_date": frappe.format(inv.due_date, "Date"),
			"overdue": days < 0,
			"school_name": school.school_name,
			"portal_link": get_url("/student-fees"),
		},
		reference=("Fee Invoice", inv.name),
	)
	if sent:
		frappe.db.set_value("Fee Invoice", inv.name, "last_reminder_on", nowdate(), update_modified=False)


# ---------------------------------------------------------------- attendance
def send_low_attendance_alerts():
	"""Weekly: tell each class teacher which of their students are below the minimum attendance this term."""
	from edu_sphere.utils.attendance import term_percent

	minimum = setting_float("min_attendance_percent", 75)
	term = setting("current_academic_term")
	if not term:
		return
	for section in frappe.get_all(
		"Class Section", filters={"is_active": 1}, fields=["name", "class_teacher"]
	):
		low = []
		for st in frappe.get_all(
			"Student",
			filters={"class_section": section.name, "status": "Active"},
			fields=["name", "student_name"],
		):
			pct = term_percent(st.name, term)
			if pct < minimum:
				low.append(f"{st.student_name}: {pct}%")
		if not low:
			continue
		user = (
			frappe.db.get_value("Teacher", section.class_teacher, "user") if section.class_teacher else None
		)
		message = _("Below {0}% attendance this term:<br>{1}").format(minimum, "<br>".join(low))
		notify_users(
			[user] if user else [],
			_("Low attendance in {0}").format(section.name),
			message,
			"Class Section",
			section.name,
		)
