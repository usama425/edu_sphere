// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Teacher", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (!frm.doc.user) {
			frm.add_custom_button(__("Create User"), () =>
				frappe.confirm(__("Create a desk login with the Teacher role for {0}?", [frm.doc.email]), () =>
					frm.call("create_user").then(() => frm.reload_doc())
				)
			);
		}
		frm.add_custom_button(__("Weekly Schedule"), () => {
			frappe.route_options = { teacher: frm.doc.name };
			frappe.set_route("school-timetable");
		});
	},
});
