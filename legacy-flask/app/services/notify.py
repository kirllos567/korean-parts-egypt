"""Email notifications over SMTP. Without SMTP settings nothing is sent and the
outbox records 'not_configured' — the application never pretends delivery."""
import logging
import smtplib
import threading
from email.message import EmailMessage

log = logging.getLogger("notify")


def configured(cfg):
    return bool(cfg.get("SMTP_HOST") and cfg.get("MAIL_FROM"))


def send(db, cfg, to, subject, body):
    if not to:
        return False
    status = "queued" if configured(cfg) else "not_configured"
    db.insert("outbox", {"recipient": to, "subject": subject, "status": status})
    if status != "queued":
        return False
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = cfg["MAIL_FROM"], to, subject
    msg.set_content(body)

    def deliver():
        try:
            with smtplib.SMTP(cfg["SMTP_HOST"], int(cfg.get("SMTP_PORT") or 587), timeout=15) as s:
                s.starttls()
                if cfg.get("SMTP_USER"):
                    s.login(cfg["SMTP_USER"], cfg.get("SMTP_PASSWORD", ""))
                s.send_message(msg)
        except Exception:
            log.exception("email delivery failed")

    threading.Thread(target=deliver, daemon=True).start()
    return True
