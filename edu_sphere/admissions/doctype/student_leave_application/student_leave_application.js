// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Student Leave Application", {
	refresh(frm) {
		frm.set_df_property("status", "read_only", 1);
		if (frm.is_new() || frm.doc.status !== "Open") return;
		if (frappe.user.has_role(["Teacher", "Principal", "School Admin", "System Manager"])) {
			frm.add_custom_button(__("Approve"), () => frm.call("approve").then(() => frm.reload_doc())).addClass("btn-primary");
			frm.add_custom_button(__("Reject"), () => frm.call("reject").then(() => frm.reload_doc()));
		}
	},
});
