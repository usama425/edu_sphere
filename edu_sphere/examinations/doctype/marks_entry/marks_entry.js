// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Marks Entry", {
	setup(frm) {
		frm.set_query("exam", () => ({ filters: { status: ["!=", "Results Published"] } }));
		frm.set_query("subject", () => {
			const subjects = frm._exam_subjects || [];
			return subjects.length ? { filters: { name: ["in", subjects] } } : {};
		});
	},

	refresh(frm) {
		if (frm.doc.docstatus === 0) {
			frm.add_custom_button(__("Get Students"), () =>
				frm.call({ method: "get_students", doc: frm.doc, freeze: true }).then(() => frm.refresh_field("marks"))
			);
		}
		if (frm.doc.docstatus === 1) {
			frm.dashboard.add_indicator(__("Average: {0} / {1}", [format_number(frm.doc.average_marks, null, 1), frm.doc.max_marks]), "blue");
			frm.dashboard.add_indicator(__("Passed: {0} of {1}", [frm.doc.pass_count, (frm.doc.marks || []).filter((m) => !m.is_absent).length]), "green");
		}
		load_exam_subjects(frm);
	},

	exam: load_exam_subjects,
	class_section: load_exam_subjects,
});

frappe.ui.form.on("Marks Entry Row", {
	marks_obtained(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (frm.doc.max_marks && row.marks_obtained > frm.doc.max_marks) {
			frappe.show_alert({ message: __("Row {0}: marks cannot exceed {1}", [row.idx, frm.doc.max_marks]), indicator: "red" });
		}
	},
	is_absent(frm, cdt, cdn) {
		if (locals[cdt][cdn].is_absent) frappe.model.set_value(cdt, cdn, "marks_obtained", 0);
	},
});

function load_exam_subjects(frm) {
	if (!frm.doc.exam || !frm.doc.class_section) return;
	Promise.all([
		frappe.db.get_doc("Exam", frm.doc.exam),
		frappe.db.get_value("Class Section", frm.doc.class_section, "school_class"),
	]).then(([exam, { message }]) => {
		const school_class = message && message.school_class;
		const papers = (exam.schedule || []).filter((r) => r.school_class === school_class);
		frm._exam_subjects = papers.map((r) => r.subject);
		const paper = papers.find((r) => r.subject === frm.doc.subject);
		if (paper && frm.doc.docstatus === 0) {
			frm.doc.max_marks = paper.max_marks;
			frm.doc.pass_marks = paper.pass_marks;
			frm.refresh_fields(["max_marks", "pass_marks"]);
		}
	});
}
