from __future__ import annotations

import logging
from typing import Any

from src.market_data.config import DEFAULT_VENDOR_ORDER
from src.market_data.providers.registry import get_provider
from src.market_data.symbols import is_cn_symbol, normalize_symbol

logger = logging.getLogger(__name__)


def is_cn_market_symbol(symbol: str) -> bool:
    return is_cn_symbol(symbol)


def _get_market_key(symbol: str) -> str:
    return "cn" if is_cn_market_symbol(symbol) else "default"


def get_provider_chain(symbol: str, category: str) -> list[str]:
    market_key = _get_market_key(normalize_symbol(symbol))
    return list(DEFAULT_VENDOR_ORDER.get(market_key, {}).get(category, []))


def get_provider_for_category(symbol: str, category: str):
    for provider_name in get_provider_chain(symbol, category):
        provider = get_provider(provider_name)
        if provider is not None:
            return provider
    return None


def _get_empty_result_for_category(category: str):
    return [] if category != "realtime_quotes" else {}


def _call_first_available(symbol: str, category: str, method_name: str, *args, **kwargs):
    result, _source = _call_first_available_with_source(
        symbol,
        category,
        method_name,
        *args,
        **kwargs,
    )
    return result


def _call_first_available_with_source(
    symbol: str,
    category: str,
    method_name: str,
    *args,
    provider_names: list[str] | None = None,
    strict_source: bool = False,
    **kwargs,
):
    chosen_provider_names = provider_names or get_provider_chain(symbol, category)
    for provider_name in chosen_provider_names:
        provider = get_provider(provider_name)
        if provider is None:
            continue
        method = getattr(provider, method_name)
        try:
            result = method(*args, **kwargs)
        except Exception as exc:
            logger.warning(
                "Market data provider %s failed for %s/%s: %s",
                provider_name,
                category,
                symbol,
                exc,
            )
            if strict_source:
                raise RuntimeError(
                    f"Approved K-line source {provider_name!r} failed: {exc}"
                ) from exc
            continue
        if result or strict_source:
            return result, provider_name
    return _get_empty_result_for_category(category), None


def get_prices_for_symbol(
    symbol: str,
    start_date: str,
    end_date: str,
    interval: str = "1d",
    adjust: str | None = None,
):
    prices, _source = get_prices_for_symbol_with_source(
        symbol,
        start_date,
        end_date,
        interval=interval,
        adjust=adjust,
    )
    return prices


def get_prices_for_symbol_with_source(
    symbol: str,
    start_date: str,
    end_date: str,
    interval: str = "1d",
    adjust: str | None = None,
    provider_names: list[str] | None = None,
    strict_source: bool = False,
):
    normalized = normalize_symbol(symbol)
    return _call_first_available_with_source(
        normalized,
        "prices",
        "get_prices",
        normalized,
        start_date,
        end_date,
        interval=interval,
        adjust=adjust,
        provider_names=provider_names,
        strict_source=strict_source,
    )


def get_financial_metrics_for_symbol(symbol: str, end_date: str, period: str = "ttm", limit: int = 10):
    normalized = normalize_symbol(symbol)
    return _call_first_available(
        normalized,
        "financial_metrics",
        "get_financial_metrics",
        normalized,
        end_date,
        period=period,
        limit=limit,
    )


def get_company_news_for_symbol(symbol: str, end_date: str, start_date: str | None = None, limit: int = 1000):
    normalized = normalize_symbol(symbol)
    return _call_first_available(
        normalized,
        "news",
        "get_company_news",
        normalized,
        end_date,
        start_date=start_date,
        limit=limit,
    )


def get_insider_trades_for_symbol(symbol: str, end_date: str, start_date: str | None = None, limit: int = 1000):
    normalized = normalize_symbol(symbol)
    return _call_first_available(
        normalized,
        "insider_trades",
        "get_insider_trades",
        normalized,
        end_date,
        start_date=start_date,
        limit=limit,
    )


def search_securities(query: str) -> list[dict[str, Any]]:
    for provider_name in DEFAULT_VENDOR_ORDER["cn"]["search"]:
        provider = get_provider(provider_name)
        if provider is None:
            continue
        results = provider.search_securities(query)
        if results:
            return results
    return []


def get_realtime_quotes(symbols: list[str]) -> dict[str, dict[str, Any]]:
    if not symbols:
        return {}

    normalized = [normalize_symbol(symbol) for symbol in symbols]
    for provider_name in DEFAULT_VENDOR_ORDER["cn"]["realtime_quotes"]:
        provider = get_provider(provider_name)
        if provider is None:
            continue
        results = provider.get_realtime_quotes(normalized)
        if results:
            return results
    return {}
