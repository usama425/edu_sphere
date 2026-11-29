// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.query_reports["Exam Result Analysis"] = {
	filters: [
		{ fieldname: "exam", label: __("Exam"), fieldtype: "Link", options: "Exam", reqd: 1 },
		{ fieldname: "class_section", label: __("Section"), fieldtype: "Link", options: "Class Section" },
		{ fieldname: "view", label: __("View"), fieldtype: "Select", options: ["Subjects", "Students"], default: "Subjects" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (!data) return value;
		if (column.fieldname === "pass_percent") {
			const color = data.pass_percent >= 90 ? "green" : data.pass_percent >= 70 ? "orange" : "red";
			value = `<span style="color: var(--${color}-600); font-weight: 600">${value}</span>`;
		}
		if (column.fieldname === "result") value = `<span style="color: var(--${data.result === "Pass" ? "green" : "red"}-600)">${value}</span>`;
		return value;
	},
};
