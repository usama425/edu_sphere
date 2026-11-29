// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Grade Card", {
	refresh(frm) {
		if (frm.is_new()) return;
		const color = frm.doc.result === "Pass" ? "green" : "red";
		edu_sphere.summary(frm, [
			{ label: __("Percentage"), value: `${format_number(frm.doc.percentage || 0, null, 1)}%` },
			{ label: __("Grade"), value: frm.doc.overall_grade || "-" },
			{ label: __("GPA"), value: format_number(frm.doc.gpa || 0, null, 2) },
			{ label: __("Result"), value: __(frm.doc.result || ""), color },
			{ label: __("Rank"), value: frm.doc.rank ? `${frm.doc.rank} / ${frm.doc.section_strength}` : "-" },
			{ label: __("Attendance"), value: `${format_number(frm.doc.attendance_percent || 0, null, 1)}%` },
		]);
	},
});
