// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.query_reports["Admission Funnel"] = {
	filters: [{ fieldname: "academic_year", label: __("Academic Year"), fieldtype: "Link", options: "Academic Year" }],
};
