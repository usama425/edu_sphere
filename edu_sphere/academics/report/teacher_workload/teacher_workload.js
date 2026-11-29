// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.query_reports["Teacher Workload"] = {
	filters: [{ fieldname: "academic_term", label: __("Term"), fieldtype: "Link", options: "Academic Term" }],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (data && column.fieldname === "utilisation") {
			const color = data.utilisation > 100 ? "red" : data.utilisation >= 70 ? "green" : "orange";
			value = `<span style="color: var(--${color}-600); font-weight: 600">${value}</span>`;
		}
		return value;
	},
};
