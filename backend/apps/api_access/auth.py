from django.contrib.auth.models import AnonymousUser
from django.utils import timezone
from rest_framework import authentication, exceptions, permissions

from shared.tokens import hash_token

from .models import ApiToken


class ApiTokenAuthentication(authentication.BaseAuthentication):
    """`Authorization: Bearer <token>` auth for the public API. Sets
    request.auth to the ApiToken (whose .organization scopes the request)."""

    keyword = "Bearer"

    def authenticate(self, request):
        parts = request.headers.get("Authorization", "").split()
        if len(parts) != 2 or parts[0] != self.keyword:
            return None
        token = (
            ApiToken.objects.select_related("organization")
            .filter(token_hash=hash_token(parts[1]), revoked=False)
            .first()
        )
        if token is None:
            raise exceptions.AuthenticationFailed("Invalid or revoked API token.")
        ApiToken.objects.filter(pk=token.pk).update(last_used_at=timezone.now())
        return (AnonymousUser(), token)

    def authenticate_header(self, request):
        return self.keyword


class HasApiToken(permissions.BasePermission):
    def has_permission(self, request, view):
        from .models import ApiToken as _T
        return isinstance(request.auth, _T)
