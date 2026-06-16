"""
Email tools — send notifications, document confirmations, and meeting invites.

Setup:
1. Use a Gmail account
2. Enable 2-Step Verification on the account
3. Go to myaccount.google.com → Security → App Passwords
4. Generate an App Password → paste into EMAIL_APP_PASSWORD in .env
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from langchain_core.tools import tool
from config import get_settings

logger = logging.getLogger(__name__)


def _send(to: str, subject: str, body: str) -> bool:
    """Send an email via Gmail SMTP. Returns True on success."""
    settings = get_settings()
    if not settings.email_address or not settings.email_app_password:
        logger.warning("Email not configured — skipping send.")
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.email_address
        msg["To"] = to
        msg.attach(MIMEText(body, "plain", "utf-8"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(settings.email_address, settings.email_app_password)
            server.sendmail(settings.email_address, to, msg.as_string())
        logger.info("Email sent to %s: %s", to, subject)
        return True
    except Exception as e:
        logger.error("Email send failed: %s", e)
        return False


@tool
def send_email_notification(to_email: str, subject: str, body: str) -> str:
    """
    Send an email notification to any address.

    Args:
        to_email: Recipient email address.
        subject: Email subject line.
        body: Email body text.
    """
    ok = _send(to_email, subject, body)
    return f"Email sent to {to_email}." if ok else "Email not configured — add EMAIL_ADDRESS and EMAIL_APP_PASSWORD to .env."


@tool
def send_document_ready_notification(employee_name: str, employee_email: str, document_type: str, pickup_instructions: str = "") -> str:
    """
    Notify an employee that their requested document is ready.

    Args:
        employee_name: Full name of the employee.
        employee_email: Their email address.
        document_type: Type of document that is ready.
        pickup_instructions: Where/how to collect it (optional).
    """
    subject = f"Ваш документ готов: {document_type}"
    body = f"""Уважаемый(ая) {employee_name},

Ваш запрошенный документ готов: {document_type}.

{f"Инструкции по получению: {pickup_instructions}" if pickup_instructions else "Пожалуйста, свяжитесь с HR для получения документа."}

С уважением,
Отдел кадров"""
    ok = _send(employee_email, subject, body)
    return f"Document ready notification sent to {employee_email}." if ok else "Email not configured."


@tool
def send_meeting_invite(to_email: str, meeting_title: str, date: str, time: str, location: str = "", agenda: str = "") -> str:
    """
    Send a meeting invitation email.

    Args:
        to_email: Recipient email address.
        meeting_title: Title of the meeting.
        date: Meeting date (e.g. '20/06/2026').
        time: Meeting time (e.g. '10:00').
        location: Room or link (optional).
        agenda: Meeting agenda (optional).
    """
    subject = f"Приглашение на встречу: {meeting_title}"
    location_str = f"\nМесто: {location}" if location else ""
    agenda_str = f"\n\nПовестка дня:\n{agenda}" if agenda else ""
    body = f"""Вы приглашены на встречу.

Тема: {meeting_title}
Дата: {date}
Время: {time}{location_str}{agenda_str}

С уважением,
Операционный отдел"""
    ok = _send(to_email, subject, body)
    return f"Meeting invite sent to {to_email}." if ok else "Email not configured."


@tool
def send_expiry_alert_email(to_email: str, employee_name: str, document_type: str, expiry_date: str, days_remaining: int) -> str:
    """
    Send a document expiry alert email to HR or the employee.

    Args:
        to_email: Recipient email.
        employee_name: Name of the employee whose document is expiring.
        document_type: Type of document (e.g. Visa, Passport).
        expiry_date: The expiry date string.
        days_remaining: How many days until expiry.
    """
    urgency = "СРОЧНО: " if days_remaining <= 7 else ""
    subject = f"{urgency}Истекает срок действия документа — {employee_name}"
    body = f"""УВЕДОМЛЕНИЕ О СРОКЕ ДЕЙСТВИЯ ДОКУМЕНТА

Сотрудник: {employee_name}
Документ: {document_type}
Дата истечения: {expiry_date}
Осталось дней: {days_remaining}

{"⚠️ ТРЕБУЕТСЯ НЕМЕДЛЕННОЕ ДЕЙСТВИЕ" if days_remaining <= 7 else "Пожалуйста, начните процесс продления заранее."}

С уважением,
HR-агент"""
    ok = _send(to_email, subject, body)
    return f"Expiry alert sent to {to_email}." if ok else "Email not configured."
