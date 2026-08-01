"""Password reset via Django's signed token generator.

Request is non-enumerating (same response whether or not the email exists). The
reset link carries a uid + time-limited token; confirming sets a new password.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from shared.events import record_event
from shared.exceptions import ValidationError

User = get_user_model()


@transaction.atomic
def request_password_reset(email: str) -> None:
    user = User.objects.filter(email__iexact=(email or "").strip(), is_active=True).first()
    if user is None:
        return  # non-enumerating: caller returns the same response regardless
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    link = f"{settings.PUBLIC_APP_URL}/reset-password?uid={uid}&token={token}"
    record_event(
        event_type="password.reset_requested",
        payload={"recipient_email": user.email, "link": link},
        organization_id=None,
    )


def confirm_password_reset(*, uid: str, token: str, new_password: str) -> None:
    try:
        pk = urlsafe_base64_decode(uid).decode()
        user = User.objects.get(pk=pk)
    except Exception as exc:  # noqa: BLE001
        raise ValidationError("This reset link is invalid or has expired.") from exc
    if not default_token_generator.check_token(user, token):
        raise ValidationError("This reset link is invalid or has expired.")
    user.set_password(new_password)
    # Completing a reset proves inbox ownership → verify the email too.
    fields = ["password"]
    if not user.email_verified:
        user.email_verified = True
        fields.append("email_verified")
    user.save(update_fields=fields)
