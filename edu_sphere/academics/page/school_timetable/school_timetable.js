// School Timetable: the week of any teacher, class section or room across all active timetables.
frappe.pages["school-timetable"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("School Timetable"), single_column: true });
	wrapper.edu_timetable = new edu_sphere.SchoolTimetable(page);
};

frappe.pages["school-timetable"].on_page_show = function (wrapper) {
	const view = wrapper.edu_timetable;
	if (!view) return;
	const options = frappe.route_options || {};
	frappe.route_options = null;
	view.apply(options);
};

frappe.provide("edu_sphere");

edu_sphere.SchoolTimetable = class SchoolTimetable {
	constructor(page) {
		this.page = page;
		this.mode = page.add_field({
			fieldname: "mode", label: __("View By"), fieldtype: "Select", options: ["Teacher", "Class Section", "Room"].join("\n"),
			default: "Teacher", change: () => this.switch_mode(),
		});
		this.teacher = page.add_field({ fieldname: "teacher", label: __("Teacher"), fieldtype: "Link", options: "Teacher", change: () => this.refresh() });
		this.section = page.add_field({ fieldname: "class_section", label: __("Class Section"), fieldtype: "Link", options: "Class Section", change: () => this.refresh() });
		this.room = page.add_field({ fieldname: "room", label: __("Room"), fieldtype: "Data", change: () => this.refresh() });
		this.term = page.add_field({ fieldname: "academic_term", label: __("Term"), fieldtype: "Link", options: "Academic Term", change: () => this.refresh() });
		this.$body = $(`<div class="frappe-card p-3"></div>`).appendTo(page.main);
		this.page.set_primary_action(__("Print"), () => window.print(), "printer");
		frappe.db.get_value("School Settings", null, "current_academic_term").then(({ message }) => {
			if (message && message.current_academic_term && !this.term.get_value()) this.term.set_value(message.current_academic_term);
		});
		this.switch_mode();
	}

	apply(options) {
		if (options.teacher) { this.mode.set_value("Teacher"); this.teacher.set_value(options.teacher); }
		else if (options.class_section) { this.mode.set_value("Class Section"); this.section.set_value(options.class_section); }
		else if (options.room) { this.mode.set_value("Room"); this.room.set_value(options.room); }
		else this.refresh();
	}

	switch_mode() {
		const mode = this.mode.get_value();
		this.teacher.$wrapper.toggle(mode === "Teacher");
		this.section.$wrapper.toggle(mode === "Class Section");
		this.room.$wrapper.toggle(mode === "Room");
		this.refresh();
	}

	refresh() {
		const mode = this.mode.get_value();
		const args = { academic_term: this.term.get_value() || null };
		if (mode === "Teacher") args.teacher = this.teacher.get_value();
		if (mode === "Class Section") args.class_section = this.section.get_value();
		if (mode === "Room") args.room = this.room.get_value();
		if (!args.teacher && !args.class_section && !args.room) {
			this.$body.html(`<div class="text-muted text-center p-5">${__("Choose a {0} to see the week.", [__(mode).toLowerCase()])}</div>`);
			return;
		}
		frappe.xcall("edu_sphere.academics.doctype.timetable.timetable.get_schedule", args).then((slots) => {
			const periods = slots.filter((s) => s.subject).length;
			const heading = `<div class="d-flex justify-content-between mb-3"><b>${frappe.utils.escape_html(args.teacher || args.class_section || args.room)}</b>
				<span class="text-muted">${__("{0} lessons a week", [periods])}</span></div>`;
			this.$body.html(heading + edu_sphere.render_week(slots, { show: mode === "Class Section" ? "teacher" : "section" }));
		});
	}
};
