from __future__ import annotations

from shop.ports import EmailSender


class Notifier:
    """One place for notifications."""

    def __init__(self, email: EmailSender) -> None:
        self._email = email

    def send_email(self, to: str, subject: str, body: str) -> None:
        self._email.send(to, subject, body)
