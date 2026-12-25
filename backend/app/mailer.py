"""Plain-text email over SMTP. Used for sign-in codes only."""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.config import get_settings

logger = logging.getLogger("trustledger.mail")


class MailError(RuntimeError):
    """The message could not be handed to the mail server."""


def mail_ready() -> bool:
    s = get_settings()
    return bool(s.SMTP_HOST and s.SMTP_USER and s.SMTP_PASSWORD)


def send_mail(to: str, subject: str, body: str) -> None:
    s = get_settings()
    if not mail_ready():
        raise MailError("SMTP is not configured")
    message = EmailMessage()
    message["From"] = f"TrustLedger <{s.SMTP_USER}>"
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    context = ssl.create_default_context()
    try:
        server: smtplib.SMTP
        if s.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(s.SMTP_HOST, s.SMTP_PORT, timeout=15, context=context)
        else:
            server = smtplib.SMTP(s.SMTP_HOST, s.SMTP_PORT, timeout=15)
        with server:
            if s.SMTP_PORT != 465:
                server.starttls(context=context)
            server.login(s.SMTP_USER, s.SMTP_PASSWORD)
            server.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        logger.error("Email not sent: %s", type(exc).__name__)  # never the address or the code
        raise MailError("Email not sent") from exc
