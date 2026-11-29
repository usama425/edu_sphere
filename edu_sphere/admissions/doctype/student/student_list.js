// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.listview_settings["Student"] = {
	add_fields: ["status", "class_section"],
	get_indicator(doc) {
		return edu_sphere.indicator(doc.status);
	},
};
