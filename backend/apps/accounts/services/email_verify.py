"""Email verification via a signed token.

On signup we email a verification link; clicking it proves the user owns the
address and flips ``email_verified``. Magic-link sign-in and password reset also
verify implicitly (both require access to the inbox).
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.db import transaction

from shared.events import record_event
from shared.exceptions import ValidationError

User = get_user_model()

_SALT = "accounts.email_verify"
_MAX_AGE = 60 * 60 * 24 * 7  # 7 days


def send_verification_email(user) -> None:
    if user.email_verified:
        return
    token = signing.dumps({"uid": str(user.pk)}, salt=_SALT)
    link = f"{settings.PUBLIC_APP_URL}/verify-email?token={token}"
    record_event(
        event_type="auth.verify_email",
        payload={"recipient_email": user.email, "link": link},
        organization_id=None,
    )


@transaction.atomic
def verify_email(token: str):
    try:
        data = signing.loads(token, salt=_SALT, max_age=_MAX_AGE)
        user = User.objects.select_for_update().get(pk=data["uid"])
    except signing.SignatureExpired as exc:
        raise ValidationError("This verification link has expired. Request a new one.") from exc
    except Exception as exc:  # noqa: BLE001
        raise ValidationError("This verification link is invalid.") from exc
    if not user.email_verified:
        user.email_verified = True
        user.save(update_fields=["email_verified"])
    return user
