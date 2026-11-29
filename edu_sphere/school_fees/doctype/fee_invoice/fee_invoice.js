// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Fee Invoice", {
	refresh(frm) {
		if (frm.doc.docstatus === 1 && frm.doc.outstanding_amount > 0) {
			frm.add_custom_button(__("Record Payment"), () =>
				frappe.model.with_doctype("Fee Payment", () => {
					const pay = frappe.model.get_new_doc("Fee Payment");
					pay.student = frm.doc.student;
					pay.student_name = frm.doc.student_name;
					pay.paid_amount = frm.doc.outstanding_amount;
					const row = frappe.model.add_child(pay, "allocations");
					Object.assign(row, {
						fee_invoice: frm.doc.name,
						billing_period: frm.doc.billing_period,
						outstanding_amount: frm.doc.outstanding_amount,
						allocated_amount: frm.doc.outstanding_amount,
					});
					frappe.set_route("Form", "Fee Payment", pay.name);
				})
			).addClass("btn-primary");
		}
		if (frm.doc.late_fee_invoice) {
			frm.add_custom_button(__("Late Fee Invoice"), () => frappe.set_route("Form", "Fee Invoice", frm.doc.late_fee_invoice));
		}
	},
	student(frm) {
		if (!frm.doc.student) return;
		frappe.db.get_value("Student", frm.doc.student, "fee_concession_percent").then(({ message }) => {
			if (message && message.fee_concession_percent) {
				frappe.show_alert({ message: __("This student has a {0}% fee concession.", [message.fee_concession_percent]), indicator: "blue" });
			}
		});
	},
});

frappe.ui.form.on("Fee Invoice Item", {
	amount: calculate,
	concession: calculate,
	items_remove: calculate,
});

function calculate(frm) {
	let total = 0;
	let concession = 0;
	(frm.doc.items || []).forEach((r) => {
		r.net_amount = flt(r.amount) - flt(r.concession);
		total += flt(r.amount);
		concession += flt(r.concession);
	});
	frm.refresh_field("items");
	frm.set_value({ total_amount: total, total_concession: concession, grand_total: total - concession, outstanding_amount: total - concession });
}
