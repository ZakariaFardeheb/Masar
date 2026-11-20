"""Small adapter for the configured transactional-email HTTP endpoint."""

from __future__ import annotations

import httpx

from app.config import get_setting, required_setting


class EmailDeliveryError(RuntimeError):
    """The configured email provider could not accept a message."""


def send_email(*, to: str, subject: str, text_body: str, idempotency_key: str) -> None:
    url = get_setting("EMAIL_API_URL")
    if not url:
        raise EmailDeliveryError("EMAIL_API_URL is not configured")
    api_key = required_setting("EMAIL_API_KEY")
    from_address = required_setting("EMAIL_FROM")
    try:
        response = httpx.post(
            url,
            headers={"Authorization": f"Bearer {api_key}", "Idempotency-Key": idempotency_key},
            json={"from": from_address, "to": to, "subject": subject, "text": text_body},
            timeout=15,
        )
        response.raise_for_status()
    except (httpx.HTTPError, RuntimeError) as exc:
        raise EmailDeliveryError("The email provider rejected the message") from exc
