from __future__ import annotations

import smtplib
from email.message import EmailMessage


class SmtpEmailSender:
    def __init__(self, host: str, sender: str) -> None:
        self._host = host
        self._sender = sender

    def send(self, to: str, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self._sender, to, subject
        msg.set_content(body)
        with smtplib.SMTP(self._host) as smtp:
            smtp.send_message(msg)
