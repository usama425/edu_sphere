// Shared desk helpers for EduSphere.
frappe.provide("edu_sphere");

edu_sphere.STATUS_COLORS = {
	Active: "green", Suspended: "orange", Left: "gray", Graduated: "blue",
	Draft: "gray", Submitted: "blue", "Under Review": "orange", "Interview Scheduled": "purple",
	Approved: "green", Rejected: "red", Enrolled: "green", Withdrawn: "gray",
	Open: "orange", Unpaid: "orange", "Partly Paid": "yellow", Paid: "green", Overdue: "red", Cancelled: "red",
	Scheduled: "gray", Ongoing: "blue", "Marks Entry": "orange", "Results Published": "green",
	Pass: "green", Fail: "red", Present: "green", Absent: "red", Late: "orange", "Half Day": "yellow", Leave: "blue",
};

edu_sphere.indicator = function (status, field = "status") {
	return [__(status), edu_sphere.STATUS_COLORS[status] || "gray", `${field},=,${status}`];
};

edu_sphere.summary = function (frm, items) {
	const html = `<div class="edu-summary">${items
		.map(
			(i) => `<div class="edu-summary__item ${i.color || ""}"><div class="label">${i.label}</div>
				<div class="value">${frappe.utils.escape_html(String(i.value))}</div></div>`
		)
		.join("")}</div>`;
	frm.dashboard.set_headline_alert(html);
};

const DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const hhmm = (t) => String(t || "").slice(0, 5);

// Render slots as a week grid: rows are time slots, columns are days.
// Each slot: {day, start_time, end_time, subject, teacher_name, room, class_section, color}
edu_sphere.render_week = function (slots, { clash_rows = [], show = "teacher" } = {}) {
	if (!slots || !slots.length) return `<div class="text-muted">${__("No lessons yet.")}</div>`;
	const days = DAY_ORDER.filter((d) => slots.some((s) => s.day === d));
	const times = [...new Set(slots.map((s) => `${hhmm(s.start_time)}-${hhmm(s.end_time)}`))].sort();
	const esc = frappe.utils.escape_html;
	let html = `<table class="edu-week"><tr><th></th>${days.map((d) => `<th>${__(d)}</th>`).join("")}</tr>`;
	times.forEach((t) => {
		html += `<tr><td class="time">${t}</td>`;
		days.forEach((d) => {
			const here = slots.filter((s) => s.day === d && `${hhmm(s.start_time)}-${hhmm(s.end_time)}` === t);
			if (!here.length) {
				html += `<td><div class="edu-lesson empty">—</div></td>`;
				return;
			}
			html += `<td>${here
				.map((s) => {
					const extra = show === "section" ? s.class_section : s.teacher_name || s.teacher || "";
					const clash = clash_rows.includes(s.idx) ? "clash" : "";
					return `<div class="edu-lesson ${clash}" style="border-left-color: ${esc(s.color || "#94a3b8")}">
						<b>${esc(s.subject || __("Free"))}</b>${esc(extra || "")}${s.room ? `<br><span class="text-muted">${esc(s.room)}</span>` : ""}</div>`;
				})
				.join("")}</td>`;
		});
		html += "</tr>";
	});
	return html + "</table>";
};

// Bulk PDF download of many documents in one file (Frappe merges them).
edu_sphere.download_pdfs = function (doctype, names, format) {
	if (!names || !names.length) {
		frappe.msgprint(__("Nothing to download."));
		return;
	}
	const params = new URLSearchParams({ doctype, name: JSON.stringify(names), format, no_letterhead: 0 });
	window.open(`/api/method/frappe.utils.print_format.download_multi_pdf?${params.toString()}`);
};
