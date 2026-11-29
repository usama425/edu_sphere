// Copyright (c) 2026, Usama Abdullah and contributors
// For license information, please see license.txt

frappe.ui.form.on("Exam", {
	refresh(frm) {
		if (frm.is_new()) return;
		const published = frm.doc.status === "Results Published";
		if (!published) {
			frm.add_custom_button(__("Create Marks Entries"), () =>
				frm.call("create_marks_entries").then(({ message }) => {
					frappe.show_alert({ message: __("{0} marks entries created", [message || 0]), indicator: "green" });
					frm.reload_doc();
				})
			, __("Marks"));
			frm.add_custom_button(__("Generate Report Cards"), () =>
				frm.call({ method: "generate_grade_cards", freeze: true, freeze_message: __("Calculating results…") }).then(({ message: r }) => {
					frappe.msgprint(__("Report cards: {0} created, {1} updated, {2} already published.", [r.created, r.updated, r.skipped]));
					frm.reload_doc();
				})
			, __("Results"));
			frm.add_custom_button(__("Publish Results"), () =>
				frappe.confirm(__("Publish all report cards? Guardians will see them in the parent portal."), () =>
					frm.call({ method: "publish_results", freeze: true }).then(({ message }) => {
						frappe.show_alert({ message: __("{0} report cards published", [message || 0]), indicator: "green" });
						frm.reload_doc();
					})
				)
			, __("Results"));
		}
		frm.add_custom_button(__("Download Report Cards (PDF)"), () => section_prompt(frm, (section) =>
			frappe.xcall("edu_sphere.examinations.doctype.exam.exam.get_grade_card_names", { exam: frm.doc.name, class_section: section })
				.then((names) => edu_sphere.download_pdfs("Grade Card", names, "EduSphere Report Card"))
		), __("Results"));
		if (published) {
			frm.add_custom_button(__("Email Report Cards"), () =>
				frappe.confirm(__("Email every published report card to the guardians?"), () =>
					frm.call("email_report_cards").then(({ message }) => frappe.show_alert({ message, indicator: "blue" }))
				)
			, __("Results"));
		}
		frm.add_custom_button(__("Result Analysis"), () => frappe.set_route("query-report", "Exam Result Analysis", { exam: frm.doc.name }));
		show_progress(frm);
	},
});

function section_prompt(frm, callback) {
	frm.call("get_progress").then(({ message }) => {
		const sections = (message && message.sections) || [];
		if (!sections.length) return frappe.msgprint(__("No class sections found for this exam."));
		frappe.prompt(
			{ fieldname: "section", fieldtype: "Select", label: __("Class Section"), options: sections.join("\n"), reqd: 1, default: sections[0] },
			({ section }) => callback(section),
			__("Choose Section"),
			__("Download")
		);
	});
}

function show_progress(frm) {
	frm.call("get_progress").then(({ message: p }) => {
		if (!p || !p.sections.length) return;
		const subjects = [...new Set((frm.doc.schedule || []).map((r) => r.subject))];
		const cell = (section, subject) => {
			const e = p.entries.find((x) => x.class_section === section && x.subject === subject);
			if (!e) return `<td class="missing">—</td>`;
			const cls = e.docstatus === 1 ? "done" : "draft";
			const label = e.docstatus === 1 ? `✔ ${format_number(e.average_marks || 0, null, 1)}` : __("Draft");
			return `<td class="${cls}"><a href="/desk/marks-entry/${encodeURIComponent(e.name)}">${label}</a></td>`;
		};
		let html = `<table class="edu-progress"><tr><th>${__("Section")}</th>${subjects.map((s) => `<th>${frappe.utils.escape_html(s)}</th>`).join("")}<th>${__("Report Cards")}</th></tr>`;
		p.sections.forEach((section) => {
			const gc = p.grade_cards[section];
			html += `<tr><th>${frappe.utils.escape_html(section)}</th>${subjects.map((s) => cell(section, s)).join("")}
				<td>${gc ? __("{0} of {1} published", [gc.published, gc.total]) : "—"}</td></tr>`;
		});
		html += "</table>";
		frm.dashboard.set_headline_alert(`<div class="mb-2"><b>${__("Marks entry progress (class average shown)")}</b></div>${html}`);
	});
}
