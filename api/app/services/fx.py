"""Daily EUR/DZD rate refresh from a configured external rates endpoint."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_setting
from app.db import DatabaseUnavailable, get_engine


class FXRefreshError(RuntimeError):
    """Rate source did not return a valid exchange rate."""


def _extract_rate(payload: Any) -> Decimal:
    if not isinstance(payload, dict):
        raise FXRefreshError("Rate source returned an invalid response")
    value = payload.get("rate_dzd")
    if value is None:
        rates = payload.get("rates")
        base = str(payload.get("base", "EUR")).upper()
        if isinstance(rates, dict) and base == "EUR":
            value = rates.get("DZD")
        elif isinstance(rates, dict) and base == "DZD" and rates.get("EUR"):
            try:
                value = Decimal(1) / Decimal(str(rates["EUR"]))
            except (InvalidOperation, ZeroDivisionError) as exc:
                raise FXRefreshError("Rate source returned an invalid EUR rate") from exc
    try:
        rate = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise FXRefreshError("Rate source did not include EUR/DZD") from exc
    if not rate.is_finite() or rate <= 0:
        raise FXRefreshError("Rate source returned a non-positive EUR/DZD rate")
    return rate


def refresh_exchange_rate() -> dict[str, Any]:
    url = get_setting("FX_API_URL")
    if not url:
        raise FXRefreshError("FX_API_URL is not configured")
    try:
        response = httpx.get(url, timeout=15)
        response.raise_for_status()
        rate = _extract_rate(response.json())
    except (httpx.HTTPError, ValueError) as exc:
        raise FXRefreshError("Could not fetch a valid exchange rate") from exc
    rate_type = (get_setting("FX_RATE_TYPE", "official") or "official").lower()
    if rate_type not in {"official", "market"}:
        raise FXRefreshError("FX_RATE_TYPE must be official or market")
    try:
        with get_engine().begin() as connection:
            row = connection.execute(
                text("INSERT INTO fx_rates (currency, rate_dzd, rate_type, source, is_override) "
                     "VALUES ('EUR', :rate, :rate_type, 'api', false) "
                     "RETURNING rate_dzd, rate_type, source, fetched_at"),
                {"rate": rate, "rate_type": rate_type},
            ).mappings().one()
            return dict(row)
    except SQLAlchemyError as exc:
        raise DatabaseUnavailable("Could not save the exchange rate") from exc
