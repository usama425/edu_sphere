// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Timetable", {
	setup(frm) {
		frm.set_query("class_section", () => ({ filters: { is_active: 1 } }));
		frm.set_query("teacher", "slots", () => ({ filters: { status: "Active" } }));
	},

	refresh(frm) {
		frm.add_custom_button(__("Build Week Grid"), () => build_grid(frm), __("Tools"));
		frm.add_custom_button(__("Check Clashes"), () => check_clashes(frm, true), __("Tools"));
		if (!frm.is_new()) {
			frm.add_custom_button(__("School Timetable"), () => {
				frappe.route_options = { class_section: frm.doc.class_section };
				frappe.set_route("school-timetable");
			});
		}
		render(frm, []);
		if ((frm.doc.slots || []).length && !frm.is_dirty()) check_clashes(frm, false);
	},

	class_section(frm) {
		if (!frm.doc.class_section || frm.doc.academic_term) return;
		frappe.db.get_value("School Settings", null, "current_academic_term").then(({ message }) => {
			if (message && message.current_academic_term) frm.set_value("academic_term", message.current_academic_term);
		});
	},
});

frappe.ui.form.on("Timetable Slot", {
	subject: (frm) => render(frm, []),
	teacher: (frm) => render(frm, []),
	room: (frm) => render(frm, []),
	slots_remove: (frm) => render(frm, []),
});

function slot_rows(frm) {
	return (frm.doc.slots || []).map((s) => ({ ...s, color: (frm._subject_colors || {})[s.subject] }));
}

function render(frm, clash_rows) {
	const subjects = [...new Set((frm.doc.slots || []).map((s) => s.subject).filter(Boolean))];
	const missing = subjects.filter((s) => !(frm._subject_colors || {})[s]);
	const draw = () => frm.get_field("week_view").$wrapper.html(edu_sphere.render_week(slot_rows(frm), { clash_rows }));
	if (!missing.length) return draw();
	frappe.db.get_list("Subject", { filters: { name: ["in", missing] }, fields: ["name", "color"], limit: 100 }).then((rows) => {
		frm._subject_colors = frm._subject_colors || {};
		rows.forEach((r) => (frm._subject_colors[r.name] = r.color));
		draw();
	});
}

function check_clashes(frm, show) {
	frm.call("get_clash_report").then(({ message: r }) => {
		if (!r) return;
		render(frm, r.clashing_rows || []);
		const list = (items, cls) => items.map((i) => `<li class="${cls}">${i}</li>`).join("");
		if (r.errors.length || r.warnings.length) {
			frm.dashboard.set_headline_alert(
				`<b>${r.errors.length ? __("{0} clash(es) found", [r.errors.length]) : __("No clashes")}</b>
				<ul class="mb-0">${list(r.errors, "text-danger")}${list(r.warnings, "text-warning")}</ul>`
			);
		} else {
			frm.dashboard.set_headline_alert(`<span class="text-success">✔ ${__("No clashes. Teachers and rooms are free in every slot.")}</span>`);
		}
		if (show && !r.errors.length && !r.warnings.length) frappe.show_alert({ message: __("No clashes"), indicator: "green" });
	});
}

function build_grid(frm) {
	frappe.xcall("edu_sphere.academics.doctype.timetable.timetable.get_bell_schedule").then((b) => {
		if (!b.periods.length || !b.days.length) {
			frappe.msgprint(__("Set working days and periods in School Settings first."));
			return;
		}
		const go = () => {
			frm.clear_table("slots");
			b.days.forEach((day) =>
				b.periods.forEach((p) => {
					const row = frm.add_child("slots");
					Object.assign(row, { day, period_name: p.period_name, start_time: p.start_time, end_time: p.end_time });
				})
			);
			frm.refresh_field("slots");
			render(frm, []);
			frappe.show_alert({ message: __("{0} empty slots added. Fill in subjects and teachers.", [b.days.length * b.periods.length]), indicator: "blue" });
		};
		(frm.doc.slots || []).length ? frappe.confirm(__("Replace the existing slots with an empty week grid?"), go) : go();
	});
}
