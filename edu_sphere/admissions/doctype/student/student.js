// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Student", {
	setup(frm) {
		frm.set_query("class_section", () => ({ filters: { is_active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Fee Payment"), () => frappe.new_doc("Fee Payment", { student: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Fee Invoice"), () => frappe.new_doc("Fee Invoice", { student: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Leave Application"), () => frappe.new_doc("Student Leave Application", { student: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Attendance Report"), () =>
			frappe.set_route("query-report", "Student Attendance Summary", { class_section: frm.doc.class_section })
		, __("View"));
		if (!frm.doc.user) {
			frm.add_custom_button(__("Create Student Login"), () =>
				frappe.prompt(
					{ fieldname: "email", fieldtype: "Data", options: "Email", label: __("Student Email"), reqd: 1 },
					({ email }) => frm.call("create_portal_user", { email }).then(() => frm.reload_doc()),
					__("Student Portal Login"),
					__("Create")
				)
			, __("Actions"));
		}
		frm.call("get_overview").then(({ message: o }) => {
			if (!o) return;
			const min = 75;
			edu_sphere.summary(frm, [
				{ label: __("Attendance (Term)"), value: `${o.attendance_percent}%`, color: o.attendance_percent < min ? "red" : "green" },
				{ label: __("Fees Outstanding"), value: format_currency(o.outstanding || 0), color: o.overdue_invoices ? "red" : "" },
				{
					label: __("Latest Result"),
					value: o.latest_result ? `${o.latest_result.overall_grade || "-"} · ${format_number(o.latest_result.percentage, null, 1)}%` : "-",
					color: o.latest_result ? (o.latest_result.result === "Pass" ? "green" : "red") : "",
				},
				{ label: __("Rank"), value: o.latest_result && o.latest_result.rank ? o.latest_result.rank : "-" },
			]);
		});
	},
});
