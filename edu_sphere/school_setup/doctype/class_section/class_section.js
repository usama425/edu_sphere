// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Class Section", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Students"), () => frappe.set_route("List", "Student", { class_section: frm.doc.name, status: "Active" }));
		frm.add_custom_button(__("Mark Attendance"), () => frappe.new_doc("Attendance Register", { class_section: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Timetable"), () => frappe.new_doc("Timetable", { class_section: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Promote Students"), () => promote_dialog(frm), __("Actions"));
		frm.add_custom_button(__("Weekly Schedule"), () => {
			frappe.route_options = { class_section: frm.doc.name };
			frappe.set_route("school-timetable");
		});
		const pct = frm.doc.capacity ? Math.round(((frm.doc.student_count || 0) / frm.doc.capacity) * 100) : 0;
		frm.dashboard.add_progress(__("Seats"), pct, __("{0} of {1} seats filled", [frm.doc.student_count || 0, frm.doc.capacity || 0]));
	},
});

function promote_dialog(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Promote Students"),
		fields: [
			{
				fieldname: "to_section",
				fieldtype: "Link",
				options: "Class Section",
				label: __("Move to Section"),
				reqd: 1,
				description: __("Usually a section of the next class in the new academic year."),
				get_query: () => ({ filters: { name: ["!=", frm.doc.name], is_active: 1 } }),
			},
		],
		primary_action_label: __("Promote All Active Students"),
		primary_action({ to_section }) {
			frappe
				.xcall("edu_sphere.admissions.doctype.student.student.promote_students", { from_section: frm.doc.name, to_section })
				.then((r) => {
					d.hide();
					frappe.show_alert({ message: __("{0} students moved to {1}", [r.moved, to_section]), indicator: "green" });
					frm.reload_doc();
				});
		},
	});
	d.show();
}
