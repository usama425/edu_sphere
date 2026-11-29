"""Pure business rules (no database). Unit tested in tests/test_calculations.py."""

from datetime import date, time, timedelta

from frappe.utils import add_days, add_months, cint, flt, get_last_day, getdate


# ---------------------------------------------------------------- grading
def grade_for(percent: float, intervals: list[dict]) -> dict | None:
	"""The interval whose ``min_percent`` is the highest one not above ``percent``."""
	best = None
	for row in intervals or []:
		if flt(percent) >= flt(row["min_percent"]) and (
			best is None or flt(row["min_percent"]) > flt(best["min_percent"])
		):
			best = row
	return best


def percentage(obtained: float, maximum: float) -> float:
	return flt(obtained) / flt(maximum) * 100 if flt(maximum) else 0.0


def rank(scores: dict, dense: bool = False) -> dict:
	"""Rank keys by score, highest first. Ties share a rank.

	Standard competition ranking gives 1, 2, 2, 4; dense ranking gives 1, 2, 2, 3.
	"""
	ordered = sorted(scores.items(), key=lambda kv: flt(kv[1]), reverse=True)
	ranks, previous, current = {}, None, 0
	for position, (key, score) in enumerate(ordered, start=1):
		if score != previous:
			current = current + 1 if dense else position
			previous = score
		ranks[key] = current
	return ranks


def gpa(grade_points: list[float]) -> float:
	points = [flt(p) for p in grade_points if p is not None]
	return round(sum(points) / len(points), 2) if points else 0.0


# ---------------------------------------------------------------- attendance
ATTENDANCE_WEIGHT = {"Present": 1.0, "Late": 1.0, "Half Day": 0.5, "Absent": 0.0}


def attendance_percent(counts: dict, late_counts_as_present: bool = True) -> float:
	"""Approved leave is excluded from the working days; half days count as half."""
	weights = dict(ATTENDANCE_WEIGHT)
	if not late_counts_as_present:
		weights["Late"] = 0.5
	working = sum(cint(counts.get(s)) for s in weights)
	if not working:
		return 100.0
	attended = sum(cint(counts.get(s)) * w for s, w in weights.items())
	return round(attended / working * 100, 1)


# ---------------------------------------------------------------- timetable
def to_minutes(value) -> int:
	"""Accepts "HH:MM[:SS]", datetime.time or timedelta (how MariaDB returns TIME columns)."""
	if isinstance(value, timedelta):
		return int(value.total_seconds() // 60)
	if isinstance(value, time):
		return value.hour * 60 + value.minute
	parts = str(value).split(":")
	return int(parts[0]) * 60 + int(parts[1])


def overlaps(start_a, end_a, start_b, end_b) -> bool:
	"""Half-open intervals: a period ending at 09:30 does not clash with one starting at 09:30."""
	return to_minutes(start_a) < to_minutes(end_b) and to_minutes(start_b) < to_minutes(end_a)


def find_clashes(slots: list[dict], key: str) -> list[tuple[dict, dict]]:
	"""Pairs of slots on the same day that overlap in time and share the same ``key`` (teacher or room)."""
	clashes = []
	for i, a in enumerate(slots):
		if not a.get(key):
			continue
		for b in slots[i + 1 :]:
			if (
				b.get(key) == a[key]
				and b["day"] == a["day"]
				and overlaps(a["start_time"], a["end_time"], b["start_time"], b["end_time"])
			):
				clashes.append((a, b))
	return clashes


# ---------------------------------------------------------------- fees
FREQUENCY_MONTHS = {"Monthly": 1, "Quarterly": 3, "Termly": 4, "Annually": 12}


def billing_period(frequency: str, period_start) -> tuple[str, date, date]:
	"""Label and date range of the billing period that starts on ``period_start``."""
	start = getdate(period_start)
	months = FREQUENCY_MONTHS.get(frequency)
	if not months:
		return ("One-time", start, start)
	end = getdate(get_last_day(add_months(start, months - 1)))
	label = start.strftime("%b %Y") if months == 1 else f"{start.strftime('%b')}–{end.strftime('%b %Y')}"
	return label, start, end


def concession_amount(amount: float, percent: float, applicable: bool) -> float:
	return round(flt(amount) * flt(percent) / 100, 2) if applicable and flt(percent) > 0 else 0.0


def allocate_oldest_first(amount: float, invoices: list[dict]) -> tuple[list[dict], float]:
	"""Spread a payment over invoices (oldest due date first). Returns (allocations, unallocated)."""
	remaining = flt(amount, 2)
	allocations = []
	for inv in sorted(invoices, key=lambda i: (getdate(i["due_date"]), i["name"])):
		if remaining <= 0:
			break
		pay = min(flt(inv["outstanding_amount"], 2), remaining)
		if pay > 0:
			allocations.append({"fee_invoice": inv["name"], "allocated_amount": pay})
			remaining = flt(remaining - pay, 2)
	return allocations, remaining


def invoice_status(grand_total: float, outstanding: float, due_date, today, docstatus: int = 1) -> str:
	if docstatus == 0:
		return "Draft"
	if docstatus == 2:
		return "Cancelled"
	if flt(outstanding) <= 0:
		return "Paid"
	if getdate(due_date) < getdate(today):
		return "Overdue"
	return "Partly Paid" if flt(outstanding) < flt(grand_total) else "Unpaid"


def late_fee_due(due_date, today, grace_days: int) -> bool:
	return getdate(today) > getdate(add_days(due_date, cint(grace_days)))


# ---------------------------------------------------------------- students
def age_on(date_of_birth, on_date) -> int:
	dob, on = getdate(date_of_birth), getdate(on_date)
	return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))
