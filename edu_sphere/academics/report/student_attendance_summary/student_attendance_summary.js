// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.query_reports["Student Attendance Summary"] = {
	filters: [
		{ fieldname: "academic_term", label: __("Term"), fieldtype: "Link", options: "Academic Term" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date" },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date" },
		{ fieldname: "school_class", label: __("Class"), fieldtype: "Link", options: "School Class" },
		{ fieldname: "class_section", label: __("Section"), fieldtype: "Link", options: "Class Section" },
		{ fieldname: "below_minimum", label: __("Only Below Minimum"), fieldtype: "Check" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname === "percent") {
			const color = data.percent >= 90 ? "green" : data.percent >= 75 ? "orange" : "red";
			value = `<span style="color: var(--${color}-600); font-weight: 600">${value}</span>`;
		}
		if (data && column.fieldname === "absent" && data.absent) value = `<span style="color: var(--red-600)">${value}</span>`;
		return value;
	},
};
