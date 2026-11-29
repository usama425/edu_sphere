// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Guardian", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (!frm.doc.user) {
			frm.add_custom_button(__("Invite to Parent Portal"), () => {
				if (!frm.doc.email) return frappe.msgprint(__("Add an email address first."));
				frappe.confirm(__("Create a parent portal login for {0}?", [frm.doc.email]), () =>
					frm.call("invite_to_portal").then(() => frm.reload_doc())
				);
			});
		}
		frm.call("get_children").then(({ message }) => {
			if (!message || !message.length) return;
			const links = message
				.map((c) => `<a href="/desk/student/${encodeURIComponent(c.student)}">${frappe.utils.escape_html(c.student)}</a> (${__(c.relation)})`)
				.join(", ");
			frm.dashboard.set_headline_alert(`${__("Children")}: ${links}`);
		});
	},
});
