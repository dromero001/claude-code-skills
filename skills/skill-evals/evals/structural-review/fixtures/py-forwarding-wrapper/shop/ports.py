from __future__ import annotations

from typing import Protocol


class EmailSender(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


class Orders(Protocol):
    def mark_confirmed(self, order_id: str) -> str:
        """Marks the order confirmed and returns the customer's e-mail."""
