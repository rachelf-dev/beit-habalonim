"""Developer Header
HE: בדיקות לתבניות ההתראות, לבחירת הערוץ ולבורר הספקים: כל סוג מוצג בעברית בשני הערוצים, לקוח מקבל
HE: רק בערוץ ההתחברות שלו, וערך ספק לא מוכר נדחה.
HE: בודקות את app/notifications (templates, channels, providers/factory); אין נקודות קצה.
EN: Tests for notification templates, channel selection and the provider factory: every type
EN: renders in Hebrew on both channels, a customer gets only their login channel, and an unknown
EN: provider is refused. Tests app/notifications (templates, channels, providers/factory); no
EN: endpoints.
"""

import re

import pytest

from app.core.config import Settings
from app.domain.enums import Channel, IdentifierType, NotificationType
from app.models.users import User
from app.notifications.channels import (
    MissingAddressError,
    admin_channels,
    customer_recipient,
    login_code_recipient,
)
from app.notifications.providers.factory import ProviderConfigError, build_providers
from app.notifications.providers.fake import FakeEmailProvider, FakeWhatsAppProvider
from app.notifications.providers.smtp import SmtpEmailProvider
from app.notifications.templates import (
    EMAIL_ONLY_TYPES,
    SAMPLE_PARAMS,
    TemplateError,
    render_email,
    render_whatsapp,
    required_params,
)

HEBREW = re.compile(r"[֐-׿]")
MARKETING_WORDS = ("מבצע", "הנחה", "קופון", "חדש בחנות")


@pytest.mark.parametrize("notification_type", list(NotificationType))
def test_every_type_renders_email_in_hebrew(notification_type: NotificationType) -> None:
    params = SAMPLE_PARAMS[notification_type]
    email = render_email(notification_type, params)

    assert HEBREW.search(email.subject)
    assert HEBREW.search(email.text)
    assert 'dir="rtl"' in email.html and 'lang="he"' in email.html
    for value in params.values():
        assert value in email.text
    assert not any(word in email.text for word in MARKETING_WORDS)


@pytest.mark.parametrize(
    "notification_type", [t for t in NotificationType if t not in EMAIL_ONLY_TYPES]
)
def test_every_type_renders_whatsapp_template(notification_type: NotificationType) -> None:
    params = SAMPLE_PARAMS[notification_type]
    message = render_whatsapp(notification_type, params)

    assert message.language == "he"
    assert message.template_name
    assert message.params == tuple(params[name] for name in required_params(notification_type))
    assert HEBREW.search(message.preview)


def test_feedback_is_email_only() -> None:
    assert EMAIL_ONLY_TYPES == {NotificationType.FEEDBACK}
    with pytest.raises(TemplateError):
        render_whatsapp(NotificationType.FEEDBACK, SAMPLE_PARAMS[NotificationType.FEEDBACK])


def test_feedback_email_keeps_message_lines() -> None:
    params = {
        **SAMPLE_PARAMS[NotificationType.FEEDBACK],
        "message": "שורה ראשונה\nשורה <b>שנייה</b>",
    }
    email = render_email(NotificationType.FEEDBACK, params)
    assert "שורה ראשונה\nשורה <b>שנייה</b>" in email.text
    assert "<b>" not in email.html
    assert email.html.count("<p ") == len(email.text.splitlines())


def test_login_code_template_content() -> None:
    email = render_email(NotificationType.LOGIN_CODE, {"code": "987654", "minutes": "10"})
    assert "987654" not in email.subject
    assert "987654" in email.text
    assert "987654" in email.html
    assert "10 דקות" in email.text

    whatsapp = render_whatsapp(NotificationType.LOGIN_CODE, {"code": "987654", "minutes": "10"})
    assert whatsapp.template_name == "login_code"
    assert whatsapp.params == ("987654", "10")


def test_missing_param_is_a_template_error() -> None:
    with pytest.raises(TemplateError):
        render_email(NotificationType.ORDER_APPROVED, {"order_id": "5"})
    with pytest.raises(TemplateError):
        render_whatsapp(NotificationType.ORDER_APPROVED, {"order_id": "5", "payment_info": ""})


def test_email_html_escapes_params() -> None:
    params = {"order_id": "7", "payment_info": "<script>alert(1)</script>"}
    email = render_email(NotificationType.ORDER_APPROVED, params)
    assert "<script>" not in email.html
    assert "&lt;script&gt;" in email.html


# ----- Channel selection ------------------------------------------------------------------


def test_login_code_goes_to_the_identifier_channel() -> None:
    phone = login_code_recipient("+972501234567", IdentifierType.PHONE)
    email = login_code_recipient("a@example.com", IdentifierType.EMAIL)
    assert (phone.channel, phone.address) == (Channel.WHATSAPP, "+972501234567")
    assert (email.channel, email.address) == (Channel.EMAIL, "a@example.com")


def test_phone_customer_gets_whatsapp_only() -> None:
    user = User(id=1, whatsapp_phone="+972501234567", preferred_channel=Channel.WHATSAPP)
    recipient = customer_recipient(user)
    assert (recipient.channel, recipient.address, recipient.user_id) == (
        Channel.WHATSAPP,
        "+972501234567",
        1,
    )


def test_email_customer_gets_email_only() -> None:
    user = User(id=2, email="b@example.com", preferred_channel=Channel.EMAIL)
    recipient = customer_recipient(user)
    assert (recipient.channel, recipient.address) == (Channel.EMAIL, "b@example.com")


def test_customer_without_address_for_channel_is_an_error() -> None:
    user = User(id=3, email="c@example.com", preferred_channel=Channel.WHATSAPP)
    with pytest.raises(MissingAddressError):
        customer_recipient(user)


def test_admin_gets_both_channels() -> None:
    settings = Settings(admin_email="admin@example.com", admin_whatsapp_phone="+972509999999")
    assert admin_channels(settings) == {
        Channel.EMAIL: "admin@example.com",
        Channel.WHATSAPP: "+972509999999",
    }


# ----- Provider factory -------------------------------------------------------------------


def test_factory_builds_configured_providers() -> None:
    providers = build_providers(Settings(email_provider="smtp", whatsapp_provider="fake"))
    assert isinstance(providers.email, SmtpEmailProvider)
    assert isinstance(providers.whatsapp, FakeWhatsAppProvider)

    fake = build_providers(Settings(email_provider="fake", whatsapp_provider="fake"))
    assert isinstance(fake.email, FakeEmailProvider)


@pytest.mark.parametrize(
    "overrides",
    [{"email_provider": "carrier-pigeon"}, {"whatsapp_provider": "sms"}],
)
def test_factory_rejects_unknown_provider(overrides: dict[str, str]) -> None:
    with pytest.raises(ProviderConfigError):
        build_providers(Settings(**overrides))  # type: ignore[arg-type]


def test_factory_refuses_fake_whatsapp_in_production() -> None:
    settings = Settings(app_env="production", email_from="x@example.com", whatsapp_provider="fake")
    with pytest.raises(ProviderConfigError):
        build_providers(settings)
