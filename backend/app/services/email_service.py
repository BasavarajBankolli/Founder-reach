"""Test-send only. The recipient is ALWAYS the authenticated user's own address: this module has no
recipient parameter other than `owner_email`, and the route passes only the logged-in user's email."""
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from app.core.config import get_settings


class SendError(Exception):
    pass


def smtp_configured() -> bool:
    s = get_settings()
    return bool(s.smtp_user and s.smtp_app_password)


def send_test_email(owner_email: str, subject: str, body: str, draft_id: int, founder_name: str) -> str:
    """Returns 'smtp' or 'local'. Raises SendError."""
    s = get_settings()
    msg = EmailMessage()
    msg["Subject"] = f"[FounderReach TEST] {subject}"
    msg["To"] = owner_email
    msg["From"] = s.smtp_user or "founderreach@localhost"
    msg.set_content(f"-- TEST SEND to yourself. This was NOT sent to {founder_name}. --\n\n{body}")
    if smtp_configured():
        try:
            with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
                smtp.starttls()
                smtp.login(s.smtp_user, s.smtp_app_password)
                smtp.send_message(msg)
            return "smtp"
        except (smtplib.SMTPException, OSError) as e:
            raise SendError(f"SMTP error: {type(e).__name__}") from e
    out = Path(s.outbox_dir); out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    (out / f"draft{draft_id}-{stamp}.eml").write_bytes(bytes(msg))
    return "local"
