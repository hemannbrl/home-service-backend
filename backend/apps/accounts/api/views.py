from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import IntegrityError
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from shared.exceptions import ConflictError

from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    MagicLinkRequestSerializer,
    MagicLinkVerifySerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
)

User = get_user_model()


class AuthThrottle(AnonRateThrottle):
    """HSI-5: tight per-IP throttle for credential endpoints (login/register)."""

    scope = "auth"


@method_decorator(ensure_csrf_cookie, name="get")
class CSRFView(APIView):
    """Sets the csrftoken cookie so the SPA can send X-CSRFToken on writes."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"detail": "CSRF cookie set."})


class RegisterView(APIView):
    """Create a user account. Organization membership is established separately."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        # Rely on the unique-email constraint rather than a check-then-create, so two
        # concurrent signups can't both pass an existence check and 500 on the insert.
        try:
            user = User.objects.create_user(
                email=email,
                password=serializer.validated_data["password"],
                full_name=serializer.validated_data.get("full_name", ""),
            )
        except IntegrityError as exc:
            raise ConflictError("An account with this email already exists.") from exc

        from apps.accounts.services.email_verify import send_verification_email

        send_verification_email(user)
        # No authenticate() call here set a backend, so name it explicitly (keeps
        # working if a second auth backend is ever configured).
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request,
            username=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
        if user is None:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        login(request, user)
        return Response(UserSerializer(user).data)


class AcceptInviteView(APIView):
    """HSI-14: accept an invitation by setting a password; activates the account."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        from apps.organizations.services.accept_invitation import (
            AcceptInvitationCommand,
            accept_invitation,
        )

        token = request.data.get("token", "")
        password = request.data.get("password", "")
        if not password:
            from shared.exceptions import ValidationError

            raise ValidationError("A password is required.")
        membership = accept_invitation(
            AcceptInvitationCommand(
                token=token,
                password=password,
                full_name=request.data.get("full_name", ""),
            )
        )
        login(request, membership.user, backend="django.contrib.auth.backends.ModelBackend")
        return Response(
            {"user": UserSerializer(membership.user).data, "organization": str(membership.organization_id)}
        )


class MagicLinkRequestView(APIView):
    """Email a passwordless sign-in link. Non-enumerating."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        from apps.accounts.services.magic_link import request_magic_link

        serializer = MagicLinkRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_magic_link(serializer.validated_data["email"])
        return Response({"detail": "If that email is valid, we've sent a sign-in link."})


class MagicLinkVerifyView(APIView):
    """Consume a magic-link token and start a session."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        from apps.accounts.services.magic_link import verify_magic_link

        serializer = MagicLinkVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = verify_magic_link(serializer.validated_data["token"])
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return Response(UserSerializer(user).data)


class VerifyEmailView(APIView):
    """Confirm an email-verification token."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        from apps.accounts.services.email_verify import verify_email

        token = request.data.get("token", "")
        user = verify_email(token)
        return Response({"detail": "Your email is verified.", "email": user.email})


class ResendVerificationView(APIView):
    """Re-send the verification email to the signed-in user."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        from apps.accounts.services.email_verify import send_verification_email

        send_verification_email(request.user)
        return Response({"detail": "Verification email sent."})


class PasswordResetRequestView(APIView):
    """Email a reset link. Always returns the same response (non-enumerating)."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        from apps.accounts.services.password_reset import request_password_reset

        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_password_reset(serializer.validated_data["email"])
        return Response(
            {"detail": "If an account exists for that email, we've sent a reset link."}
        )


class PasswordResetConfirmView(APIView):
    """Set a new password from a valid reset link."""

    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        from apps.accounts.services.password_reset import confirm_password_reset

        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirm_password_reset(
            uid=serializer.validated_data["uid"],
            token=serializer.validated_data["token"],
            new_password=serializer.validated_data["password"],
        )
        return Response({"detail": "Your password has been reset. You can now sign in."})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class AccountProfileView(APIView):
    """Update the signed-in user's name / email."""

    permission_classes = [IsAuthenticated]

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user

        if "full_name" in data:
            user.full_name = data["full_name"]

        new_email = (data.get("email") or "").strip().lower()
        if new_email and new_email != user.email.lower():
            if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
                return Response({"email": ["That email is already in use."]}, status=status.HTTP_400_BAD_REQUEST)
            # Changing email is sensitive — confirm with the current password when one is set.
            if user.has_usable_password() and not user.check_password(data.get("current_password", "")):
                return Response(
                    {"current_password": ["Enter your current password to change your email."]},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            user.email = new_email
            # BUG-1: the new inbox is unproven — drop verification (which gates all
            # cross-org portal data) and send a fresh verification email.
            user.email_verified = False
            user.save()
            from apps.accounts.services.email_verify import send_verification_email

            send_verification_email(user)
            return Response(UserSerializer(user).data)

        user.save()
        return Response(UserSerializer(user).data)


class ChangePasswordView(APIView):
    """Set or change the signed-in user's password."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.contrib.auth import update_session_auth_hash

        serializer = ChangePasswordSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        user = request.user
        # If they already have a password, verify the current one first. Passwordless
        # (magic-link) accounts can set their first password without this check.
        if user.has_usable_password() and not user.check_password(
            serializer.validated_data.get("current_password", "")
        ):
            return Response(
                {"current_password": ["Your current password is incorrect."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        update_session_auth_hash(request, user)  # keep the session alive
        return Response({"detail": "Your password has been updated."})
