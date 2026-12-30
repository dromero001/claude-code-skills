import hashlib
import secrets
from datetime import timedelta

from accounts import mail, store

VALID_FOR = timedelta(minutes=30)
ANSWER = "If that address has an account, we have sent it a link."


def _digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def ask(email, now):
    user = store.user_by_email(email)
    if user is not None:
        token = secrets.token_urlsafe(32)
        store.save_reset(user.id, _digest(token), now + VALID_FOR)
        mail.send_reset(email, token)
    return ANSWER


def change(token, new_password, now):
    reset = store.reset_by_digest(_digest(token))
    if reset is None or now > reset.expires:
        return False
    store.set_password(reset.user_id, new_password)
    return True
