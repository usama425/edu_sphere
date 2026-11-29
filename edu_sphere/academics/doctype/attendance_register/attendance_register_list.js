// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.listview_settings["Attendance Register"] = {
	add_fields: ["absent_count", "docstatus"],
	get_indicator(doc) {
		if (doc.docstatus === 0) return [__("Draft"), "gray", "docstatus,=,0"];
		if (doc.docstatus === 2) return [__("Cancelled"), "red", "docstatus,=,2"];
		return doc.absent_count ? [__("{0} Absent", [doc.absent_count]), "orange", "docstatus,=,1"] : [__("All Present"), "green", "docstatus,=,1"];
	},
};
