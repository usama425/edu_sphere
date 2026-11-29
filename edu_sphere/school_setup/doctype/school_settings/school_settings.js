// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("School Settings", {
	setup(frm) {
		frm.set_query("current_academic_term", () => ({ filters: { academic_year: frm.doc.current_academic_year } }));
	},
	refresh(frm) {
		frm.add_custom_button(__("Admission Form"), () => window.open("/apply"));
		frm.add_custom_button(__("Parent Portal"), () => window.open("/parent"));
	},
	current_academic_year(frm) {
		frm.set_value("current_academic_term", null);
	},
});
