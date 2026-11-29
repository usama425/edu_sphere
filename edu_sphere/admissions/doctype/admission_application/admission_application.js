// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

const ADMISSION_HELP = {
	Draft: __("Fill in the application, then use <b>Actions → Submit</b>."),
	Submitted: __("New application. Use <b>Actions → Start Review</b>."),
	"Under Review": __("Review the documents. Set an interview time to schedule an interview, or ask the Principal to approve / reject."),
	"Interview Scheduled": __("After the interview, record the assessment score. The Principal can then approve or reject."),
	Approved: __("Approved. Choose <b>Assign to Section</b>, save, then use <b>Actions → Enroll</b> to create the student."),
	Enrolled: __("Enrolled. The student and guardian records have been created."),
};

frappe.ui.form.on("Admission Application", {
	setup(frm) {
		frm.set_query("class_section", () => ({
			filters: { school_class: frm.doc.applying_for, academic_year: frm.doc.academic_year, is_active: 1 },
		}));
	},
	refresh(frm) {
		const help = ADMISSION_HELP[frm.doc.status];
		if (help && !frm.is_new()) frm.set_intro(help, "blue");
		if (frm.doc.student) {
			frm.add_custom_button(__("Open Student"), () => frappe.set_route("Form", "Student", frm.doc.student));
		}
		if (["Approved", "Enrolled"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Admission Letter"), () =>
				window.open(
					`/printview?doctype=Admission%20Application&name=${encodeURIComponent(frm.doc.name)}&format=EduSphere%20Admission%20Letter&trigger_print=1`
				)
			);
		}
	},
});
