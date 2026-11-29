"""Timetable clash checking.

Hard clashes (block saving):
  * the section has two lessons at the same time
  * a teacher is in two places at once, in this or any other active timetable for the same term
  * a room is used twice at the same time, in this or any other active timetable for the same term
Warnings:
  * the teacher is not listed as teaching the subject
  * the teacher's weekly load exceeds their maximum
  * a subject gets fewer / more periods than the class plan asks for
"""

from collections import Counter

import frappe
from frappe import _
from frappe.utils import cint

from edu_sphere.utils.calculations import find_clashes, overlaps, to_minutes


def _slot(row, timetable=None, section=None) -> dict:
	return {
		"name": row.get("name"),
		"idx": row.get("idx"),
		"day": row.get("day"),
		"start_time": row.get("start_time"),
		"end_time": row.get("end_time"),
		"subject": row.get("subject"),
		"teacher": row.get("teacher"),
		"room": (row.get("room") or "").strip().upper() or None,
		"timetable": timetable,
		"class_section": section,
	}


def _other_slots(doc) -> list[dict]:
	rows = frappe.db.sql(
		"""select ts.name, ts.idx, ts.day, ts.start_time, ts.end_time, ts.subject, ts.teacher, ts.room,
			tt.name as timetable, tt.class_section
		from `tabTimetable Slot` ts
		join `tabTimetable` tt on tt.name = ts.parent and ts.parenttype = 'Timetable'
		where tt.is_active = 1 and tt.academic_term = %(term)s and tt.name != %(name)s""",
		{"term": doc.academic_term, "name": doc.name or ""},
		as_dict=True,
	)
	return [_slot(r, r.timetable, r.class_section) for r in rows]


def check_timetable(doc) -> dict:
	errors, warnings, clashing_rows = [], [], set()
	mine = []
	for row in doc.slots:
		if to_minutes(row.end_time) <= to_minutes(row.start_time):
			errors.append(_("Row {0}: end time must be after start time.").format(row.idx))
			clashing_rows.add(row.idx)
			continue
		mine.append(_slot(row, doc.name, doc.class_section))

	# the section itself double-booked
	for i, a in enumerate(mine):
		for b in mine[i + 1 :]:
			if a["day"] == b["day"] and overlaps(
				a["start_time"], a["end_time"], b["start_time"], b["end_time"]
			):
				errors.append(
					_("Rows {0} and {1}: the class has two lessons at the same time on {2}.").format(
						a["idx"], b["idx"], _(a["day"])
					)
				)
				clashing_rows.update((a["idx"], b["idx"]))

	# teacher / room clashes inside this timetable
	for key, label in (("teacher", _("Teacher")), ("room", _("Room"))):
		for a, b in find_clashes(mine, key):
			if a["day"] == b["day"] and a["start_time"] == b["start_time"]:
				continue  # already reported as a class double-booking
			errors.append(
				_("Rows {0} and {1}: {2} {3} is double-booked on {4}.").format(
					a["idx"], b["idx"], label, a[key], _(a["day"])
				)
			)
			clashing_rows.update((a["idx"], b["idx"]))

	# clashes with other sections' timetables in the same term
	if doc.is_active:
		others = _other_slots(doc)
		for a in mine:
			for b in others:
				if a["day"] != b["day"] or not overlaps(
					a["start_time"], a["end_time"], b["start_time"], b["end_time"]
				):
					continue
				for key, label in (("teacher", _("Teacher")), ("room", _("Room"))):
					if a[key] and a[key] == b[key]:
						errors.append(
							_("Row {0}: {1} {2} is already in {3} at that time ({4}, {5}).").format(
								a["idx"],
								label,
								a[key],
								b["class_section"],
								_(b["day"]),
								str(b["start_time"])[:5],
							)
						)
						clashing_rows.add(a["idx"])

	warnings.extend(_load_warnings(doc, mine))
	return {"errors": errors, "warnings": warnings, "clashing_rows": sorted(clashing_rows)}


def _load_warnings(doc, mine) -> list[str]:
	warnings = []
	teachers = {s["teacher"] for s in mine if s["teacher"]}
	for teacher in teachers:
		info = (
			frappe.db.get_value(
				"Teacher", teacher, ["teacher_name", "max_periods_per_week", "status"], as_dict=True
			)
			or {}
		)
		if info.get("status") and info.status != "Active":
			warnings.append(_("{0} is marked {1}.").format(info.teacher_name, _(info.status)))
		subjects = set(
			frappe.get_all(
				"Teacher Subject", filters={"parent": teacher, "parenttype": "Teacher"}, pluck="subject"
			)
		)
		for s in mine:
			if s["teacher"] == teacher and s["subject"] and subjects and s["subject"] not in subjects:
				warnings.append(
					_("{0} is not listed as teaching {1}.").format(
						info.get("teacher_name") or teacher, s["subject"]
					)
				)
		load = frappe.db.sql(
			"""select count(*) from `tabTimetable Slot` ts
			join `tabTimetable` tt on tt.name = ts.parent and ts.parenttype = 'Timetable'
			where tt.is_active = 1 and tt.academic_term = %s and tt.name != %s and ts.teacher = %s""",
			(doc.academic_term, doc.name or "", teacher),
		)[0][0] + sum(1 for s in mine if s["teacher"] == teacher)
		limit = cint(info.get("max_periods_per_week"))
		if limit and load > limit:
			warnings.append(
				_("{0} would teach {1} periods a week (limit {2}).").format(
					info.get("teacher_name") or teacher, load, limit
				)
			)

	school_class = frappe.db.get_value("Class Section", doc.class_section, "school_class")
	if school_class:
		planned = {
			r.subject: cint(r.weekly_periods)
			for r in frappe.get_all(
				"Class Subject",
				filters={"parent": school_class, "parenttype": "School Class"},
				fields=["subject", "weekly_periods"],
			)
		}
		actual = Counter(s["subject"] for s in mine if s["subject"])
		for subject, wanted in planned.items():
			if wanted and actual.get(subject, 0) != wanted:
				warnings.append(
					_("{0}: {1} periods scheduled, the class plan asks for {2}.").format(
						subject, actual.get(subject, 0), wanted
					)
				)
	# de-duplicate while keeping order
	return list(dict.fromkeys(warnings))
