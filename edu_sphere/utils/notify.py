"""Email and in-app alerts. Email is only attempted when an outgoing account exists."""

import frappe


def can_send_email() -> bool:
	return bool(frappe.db.exists("Email Account", {"enable_outgoing": 1, "default_outgoing": 1}))


def send_email(
	recipients, subject, template, args, reference=(None, None), attachments=None, now=False
) -> bool:
	recipients = sorted({r for r in recipients or [] if r})
	if not recipients or not can_send_email():
		return False
	try:
		frappe.sendmail(
			recipients=recipients,
			subject=subject,
			template=template,
			args=args,
			reference_doctype=reference[0],
			reference_name=reference[1],
			attachments=attachments,
			now=now,
		)
		return True
	except Exception:
		frappe.log_error(title="EduSphere: email failed")
		return False


def guardian_emails(student: str, primary_only: bool = False) -> list[str]:
	filters = {"parent": student, "parenttype": "Student"}
	if primary_only:
		filters["is_primary"] = 1
	guardians = frappe.get_all("Student Guardian", filters=filters, pluck="guardian")
	if primary_only and not guardians:
		return guardian_emails(student)
	return [e for e in (frappe.db.get_value("Guardian", g, "email") for g in guardians) if e]


def notify_users(users, subject, message, doctype=None, name=None):
	users = [u for u in users or [] if u and u not in ("Guest",)]
	if not users:
		return
	try:
		from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

		enqueue_create_notification(
			users,
			{
				"type": "Alert",
				"subject": subject,
				"email_content": message,
				"document_type": doctype,
				"document_name": name,
				"from_user": "Administrator",
			},
		)
	except Exception:
		frappe.log_error(title="EduSphere: notification failed")
