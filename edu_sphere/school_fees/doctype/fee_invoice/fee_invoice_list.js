// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.listview_settings["Fee Invoice"] = {
	add_fields: ["status", "outstanding_amount", "docstatus"],
	has_indicator_for_draft: true,
	get_indicator(doc) {
		return edu_sphere.indicator(doc.status);
	},
};
