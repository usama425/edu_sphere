// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.query_reports["School Fee Defaulters"] = {
	filters: [
		{ fieldname: "school_class", label: __("Class"), fieldtype: "Link", options: "School Class" },
		{ fieldname: "class_section", label: __("Section"), fieldtype: "Link", options: "Class Section" },
		{ fieldname: "overdue_only", label: __("Overdue Only"), fieldtype: "Check", default: 1 },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname === "days_overdue" && data.days_overdue > 30) value = `<span style="color: var(--red-600); font-weight: 600">${value}</span>`;
		return value;
	},
};
