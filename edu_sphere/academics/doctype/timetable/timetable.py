# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from edu_sphere.utils.timetable import check_timetable

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class Timetable(Document):
	def validate(self):
		term_year = frappe.db.get_value("Academic Term", self.academic_term, "academic_year")
		section_year = frappe.db.get_value("Class Section", self.class_section, "academic_year")
		if term_year != section_year:
			frappe.throw(
				_("Term {0} is not in the section's academic year {1}.").format(
					self.academic_term, section_year
				)
			)
		if self.is_active:
			other = frappe.db.get_value(
				"Timetable",
				{
					"class_section": self.class_section,
					"academic_term": self.academic_term,
					"is_active": 1,
					"name": ("!=", self.name),
				},
			)
			if other:
				frappe.throw(
					_(
						"Timetable {0} is already active for this section and term. Deactivate it first."
					).format(other)
				)
		self.sort_slots()
		result = check_timetable(self)
		self.clash_count = len(result["clashing_rows"])
		if result["errors"]:
			frappe.throw("<br>".join(result["errors"]), title=_("Timetable Clashes"))
		if result["warnings"] and not self.flags.silent:
			frappe.msgprint("<br>".join(result["warnings"]), title=_("Please Check"), indicator="orange")

	def sort_slots(self):
		self.slots.sort(
			key=lambda s: (DAY_ORDER.index(s.day) if s.day in DAY_ORDER else 9, str(s.start_time))
		)
		for i, row in enumerate(self.slots, start=1):
			row.idx = i

	@frappe.whitelist()
	def get_clash_report(self):
		"""Check unsaved changes from the form without saving."""
		return check_timetable(self)


@frappe.whitelist()
def get_bell_schedule() -> dict:
	"""Working days and teaching periods from School Settings, for the "Build Week Grid" button."""
	settings = frappe.get_cached_doc("School Settings")
	return {
		"days": settings.get_working_days(),
		"periods": [
			{"period_name": p.period_name, "start_time": str(p.start_time), "end_time": str(p.end_time)}
			for p in settings.periods
			if not p.is_break
		],
	}


@frappe.whitelist()
def get_schedule(
	teacher: str | None = None,
	class_section: str | None = None,
	room: str | None = None,
	academic_term: str | None = None,
) -> list[dict]:
	"""Slots from active timetables, filtered by teacher, section or room (used by the School Timetable page)."""
	frappe.has_permission("Timetable", "read", throw=True)
	from edu_sphere.utils.settings import current_term

	conditions = ["tt.is_active = 1", "tt.academic_term = %(term)s"]
	values = {"term": academic_term or current_term() or ""}
	if teacher:
		conditions.append("ts.teacher = %(teacher)s")
		values["teacher"] = teacher
	if class_section:
		conditions.append("tt.class_section = %(section)s")
		values["section"] = class_section
	if room:
		conditions.append("upper(ts.room) = %(room)s")
		values["room"] = room.strip().upper()
	return frappe.db.sql(
		f"""select ts.day, ts.period_name, ts.start_time, ts.end_time, ts.subject, ts.teacher, ts.teacher_name, ts.room,
			tt.class_section, tt.name as timetable, s.color
		from `tabTimetable Slot` ts
		join `tabTimetable` tt on tt.name = ts.parent and ts.parenttype = 'Timetable'
		left join `tabSubject` s on s.name = ts.subject
		where {" and ".join(conditions)}
		order by ts.start_time""",
		values,
		as_dict=True,
	)
