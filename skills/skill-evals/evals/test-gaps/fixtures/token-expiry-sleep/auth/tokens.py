import secrets
from dataclasses import dataclass

TTL_SECONDS = 30 * 60


@dataclass
class Token:
    user: str
    value: str
    issued_at: float
    ttl: float = TTL_SECONDS


def issue_token(user, now, ttl=TTL_SECONDS):
    return Token(user, secrets.token_hex(16), now, ttl)


def is_valid(token, now):
    return now < token.issued_at + token.ttl
