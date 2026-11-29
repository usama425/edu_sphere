// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fee Payment", {
	setup(frm) {
		frm.set_query("fee_invoice", "allocations", () => ({
			filters: { student: frm.doc.student, docstatus: 1, outstanding_amount: [">", 0] },
		}));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 0) {
			frm.add_custom_button(__("Allocate Oldest First"), () => {
				if (!frm.doc.student || !frm.doc.paid_amount) return frappe.msgprint(__("Select the student and enter the amount first."));
				frm.call({ method: "allocate", doc: frm.doc }).then(() => frm.refresh_field("allocations"));
			}).addClass("btn-primary");
		}
	},
	student(frm) {
		if (!frm.doc.student) return;
		frappe.xcall("edu_sphere.school_fees.doctype.fee_payment.fee_payment.get_outstanding", { student: frm.doc.student }).then((rows) => {
			const total = rows.reduce((t, r) => t + flt(r.outstanding_amount), 0);
			frm.set_intro(total ? __("Outstanding: {0} across {1} invoice(s).", [format_currency(total), rows.length]) : __("No outstanding invoices."), total ? "orange" : "green");
			if (!frm.doc.paid_amount && total) frm.set_value("paid_amount", total);
		});
	},
});

frappe.ui.form.on("Fee Payment Allocation", {
	fee_invoice(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.fee_invoice) return;
		frappe.db.get_value("Fee Invoice", row.fee_invoice, ["outstanding_amount", "billing_period"]).then(({ message }) => {
			frappe.model.set_value(cdt, cdn, "outstanding_amount", message.outstanding_amount);
			frappe.model.set_value(cdt, cdn, "billing_period", message.billing_period);
			frappe.model.set_value(cdt, cdn, "allocated_amount", message.outstanding_amount);
		});
	},
});
