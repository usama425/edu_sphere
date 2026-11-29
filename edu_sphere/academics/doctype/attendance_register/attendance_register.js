// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Attendance Register", {
	setup(frm) {
		frm.set_query("class_section", () => ({ filters: { is_active: 1 } }));
	},

	refresh(frm) {
		if (frm.doc.docstatus === 0) {
			frm.add_custom_button(__("Get Students"), () => get_students(frm)).addClass("btn-primary");
			if ((frm.doc.entries || []).length) {
				["Present", "Absent"].forEach((status) =>
					frm.add_custom_button(__("Mark All {0}", [__(status)]), () => mark_all(frm, status), __("Quick Mark"))
				);
			}
		}
		show_counts(frm);
	},

	class_section(frm) {
		if (frm.doc.class_section && frm.doc.attendance_date) get_students(frm);
	},
	attendance_date(frm) {
		if (frm.doc.class_section && (frm.doc.entries || []).length) get_students(frm);
	},
});

frappe.ui.form.on("Attendance Register Entry", {
	status: (frm) => show_counts(frm),
});

function get_students(frm) {
	frm.call({ method: "get_students", doc: frm.doc, freeze: true }).then(() => {
		frm.refresh_field("entries");
		frm.refresh();
	});
}

function mark_all(frm, status) {
	(frm.doc.entries || []).forEach((row) => {
		if (row.status !== "Leave") row.status = status;
	});
	frm.refresh_field("entries");
	frm.dirty();
	show_counts(frm);
}

function show_counts(frm) {
	const rows = frm.doc.entries || [];
	if (!rows.length) return;
	const count = (s) => rows.filter((r) => r.status === s).length;
	const present = count("Present") + count("Late") + count("Half Day");
	edu_sphere.summary(frm, [
		{ label: __("Students"), value: rows.length },
		{ label: __("Present"), value: present, color: "green" },
		{ label: __("Absent"), value: count("Absent"), color: count("Absent") ? "red" : "" },
		{ label: __("Late"), value: count("Late"), color: count("Late") ? "orange" : "" },
		{ label: __("On Leave"), value: count("Leave") },
		{ label: __("Attendance"), value: `${Math.round((present / Math.max(rows.length - count("Leave"), 1)) * 100)}%` },
	]);
}
