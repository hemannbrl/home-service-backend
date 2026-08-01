"""Passwordless 'magic link' sign-in for homeowners.

Enter an email → we email a short-lived signed link → clicking it signs you in.
If no account exists for that email yet, one is created (passwordless), so a
homeowner who received a report/quote can get in without ever setting a password.
Non-enumerating: the request response is the same whether or not the email exists.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.db import transaction

from shared.events import record_event
from shared.exceptions import ValidationError

User = get_user_model()

_SALT = "accounts.magic_link"
_MAX_AGE = 60 * 30  # 30 minutes


@transaction.atomic
def request_magic_link(email: str) -> None:
    # BUG-6: don't pre-create a User here — the requester hasn't proven they own
    # the inbox yet. Sign the email itself; the account is created lazily in
    # verify_magic_link once the token (delivered to that inbox) comes back.
    email = (email or "").strip().lower()
    if not email:
        return
    token = signing.dumps({"email": email}, salt=_SALT)
    link = f"{settings.PORTAL_BASE_URL}/magic?token={token}"
    record_event(
        event_type="auth.magic_link",
        payload={"recipient_email": email, "link": link},
        organization_id=None,
    )


@transaction.atomic
def verify_magic_link(token: str):
    try:
        data = signing.loads(token, salt=_SALT, max_age=_MAX_AGE)
        email = data["email"].strip().lower()
    except signing.SignatureExpired as exc:
        raise ValidationError("This sign-in link has expired. Please request a new one.") from exc
    except Exception as exc:  # noqa: BLE001
        raise ValidationError("This sign-in link is invalid.") from exc

    # Create the (passwordless) account lazily now that the inbox is proven.
    user = User.objects.filter(email__iexact=email).first()
    if user is None:
        user = User(email=email)
        user.set_unusable_password()
    if not user.is_active:
        raise ValidationError("This account is disabled.")
    # Clicking a magic link proves inbox ownership → the email is verified.
    user.email_verified = True
    user.save()
    return user
