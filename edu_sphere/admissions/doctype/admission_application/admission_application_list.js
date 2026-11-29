// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.listview_settings["Admission Application"] = {
	add_fields: ["status"],
	has_indicator_for_draft: true,
	get_indicator(doc) {
		return edu_sphere.indicator(doc.status);
	},
	onload(listview) {
		listview.page.add_inner_button(__("Open Online Form"), () => window.open("/apply"));
	},
};
