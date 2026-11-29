// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.listview_settings["Timetable"] = {
	add_fields: ["is_active", "clash_count"],
	get_indicator(doc) {
		if (!doc.is_active) return [__("Inactive"), "gray", "is_active,=,0"];
		return doc.clash_count ? [__("Clashes"), "red", "clash_count,>,0"] : [__("Active"), "green", "is_active,=,1"];
	},
};
