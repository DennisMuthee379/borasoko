"""Optional outside connections: email alerts and WhatsApp. Both stay off until configured.

Email (any SMTP account, e.g. Gmail with an App Password):
    SMTP_HOST=smtp.gmail.com  SMTP_PORT=587  SMTP_USER=you@gmail.com  SMTP_PASS=<app password>
    NOTIFY_TO=where alerts go (defaults to the store email)

WhatsApp Business Cloud API (Meta):
    WA_TOKEN, WA_PHONE_ID, WA_VERIFY_TOKEN (you choose it), WA_APP_SECRET
"""
import hashlib
import hmac
import json
import os
import smtplib
import threading
import urllib.error
import urllib.request
from email.message import EmailMessage


def email_enabled():
    return all(os.environ.get(k) for k in ("SMTP_HOST", "SMTP_USER", "SMTP_PASS"))


def _send_email(subject, body, to):
    try:
        msg = EmailMessage()
        msg["Subject"], msg["From"], msg["To"] = subject[:150], os.environ["SMTP_USER"], to
        msg.set_content(body)
        host, port = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587"))
        if port == 465:
            s = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            s = smtplib.SMTP(host, port, timeout=15)
            s.starttls()
        with s:
            s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
            s.send_message(msg)
    except Exception as e:  # never break the website because email failed
        print("Email alert failed:", e)


def send_email(subject, body, default_to=""):
    """Fire and forget, so the customer never waits for email."""
    if not email_enabled():
        return
    to = os.environ.get("NOTIFY_TO") or default_to
    if to:
        threading.Thread(target=_send_email, args=(subject, body, to), daemon=True).start()


def wa_enabled():
    return bool(os.environ.get("WA_TOKEN") and os.environ.get("WA_PHONE_ID"))


def wa_send(to, text):
    if not wa_enabled():
        return False
    req = urllib.request.Request(
        f"https://graph.facebook.com/v20.0/{os.environ['WA_PHONE_ID']}/messages",
        data=json.dumps({"messaging_product": "whatsapp", "to": to, "type": "text",
                         "text": {"body": text[:4000]}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["WA_TOKEN"], "Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10).read()
        return True
    except (urllib.error.URLError, OSError) as e:
        print("WhatsApp send failed:", e)
        return False


def wa_valid_signature(raw, header):
    """Meta signs every webhook call. Without WA_APP_SECRET we refuse, so nobody can fake messages."""
    secret = os.environ.get("WA_APP_SECRET", "")
    if not secret or not header.startswith("sha256="):
        return False
    good = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(good, header[7:])
