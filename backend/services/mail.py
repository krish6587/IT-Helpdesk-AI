"""Optional STARTTLS relay. Only explicitly configured demo recipients receive mail."""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage


def deliver(address, status):
    allowed = os.getenv("HELPDESK_MAIL_ALLOWLIST", "").lower().split(",")
    if not address or address.lower() not in [x.strip() for x in allowed] or not os.getenv("SMTP_HOST"):
        return
    try:
        msg = EmailMessage()
        msg["From"] = os.environ["SMTP_FROM"]
        msg["To"] = address
        msg["Subject"] = "Service request update"
        msg.set_content("Your service request status is " + status + ". Sign in to the helpdesk for details.")
        with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587")), timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            smtp.send_message(msg)
    except Exception:
        logging.getLogger(__name__).warning("Request email delivery failed. Check relay settings.")

