"""PAY-2: SMS delivery no-ops safely when Twilio isn't configured."""
import pytest

from apps.notifications.services.sms import send_sms, sms_enabled

pytestmark = pytest.mark.django_db


def test_sms_noops_without_credentials(settings):
    settings.TWILIO_ACCOUNT_SID = ""
    assert sms_enabled() is False
    # Must not raise, and reports "not sent".
    assert send_sms(to="+15551234567", body="hi") is False
    assert send_sms(to="", body="hi") is False
