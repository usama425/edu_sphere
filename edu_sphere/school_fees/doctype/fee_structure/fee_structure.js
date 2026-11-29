// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fee Structure", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.is_active) return;
		frm.add_custom_button(__("Generate Invoices"), () => generate_dialog(frm)).addClass("btn-primary");
		frm.add_custom_button(__("Invoices"), () => frappe.set_route("List", "Fee Invoice", { fee_structure: frm.doc.name }));
	},
});

frappe.ui.form.on("Fee Structure Component", {
	amount: (frm) => frm.set_value("total_amount", (frm.doc.components || []).reduce((t, r) => t + flt(r.amount), 0)),
	components_remove: (frm) => frm.set_value("total_amount", (frm.doc.components || []).reduce((t, r) => t + flt(r.amount), 0)),
});

function generate_dialog(frm) {
	const today = frappe.datetime.get_today();
	const d = new frappe.ui.Dialog({
		title: __("Generate Fee Invoices"),
		fields: [
			{ fieldname: "period_start", fieldtype: "Date", label: __("Billing Period Starts"), reqd: 1, default: frappe.datetime.month_start ? frappe.datetime.month_start() : today,
			  description: __("The period label (e.g. Apr 2026) is built from this date and the billing frequency.") },
			{ fieldname: "posting_date", fieldtype: "Date", label: __("Invoice Date"), reqd: 1, default: today },
			{ fieldname: "due_date", fieldtype: "Date", label: __("Due Date"), description: __("Leave empty to use the default in School Settings.") },
			{ fieldname: "class_sections", fieldtype: "MultiSelectList", label: __("Only These Sections"),
			  get_data: (txt) => frappe.db.get_link_options("Class Section", txt, { school_class: frm.doc.school_class, academic_year: frm.doc.academic_year }) },
			{ fieldname: "submit", fieldtype: "Check", label: __("Submit Invoices"), default: 1 },
		],
		primary_action_label: __("Generate"),
		primary_action(values) {
			frm.call({ method: "generate_invoices", args: values, freeze: true, freeze_message: __("Creating invoices…") }).then(({ message: r }) => {
				d.hide();
				frappe.msgprint(
					__("{0}: {1} invoices created, {2} skipped (already billed){3}.", [r.period, r.created, r.skipped, r.failed ? __(", {0} failed (see Error Log)", [r.failed]) : ""])
				);
			});
		},
	});
	d.show();
}
