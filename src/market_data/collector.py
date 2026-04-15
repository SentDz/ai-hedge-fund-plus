from __future__ import annotations

from typing import Any

from src.data.cache import get_cache
from src.market_data.interface import get_provider_chain
from src.market_data.providers.registry import get_provider
from src.market_data.symbols import normalize_symbol


class MarketDataCollector:
    def __init__(self, provider_overrides: dict[str, Any] | None = None):
        self._provider_overrides = provider_overrides or {}
        self._cache = get_cache()

    def _get_provider(self, provider_name: str):
        return self._provider_overrides.get(provider_name) or get_provider(provider_name)

    def _call_chain(self, symbol: str, category: str, method_name: str, *args, **kwargs):
        for provider_name in get_provider_chain(symbol, category):
            provider = self._get_provider(provider_name)
            if provider is None:
                continue
            result = getattr(provider, method_name)(*args, **kwargs)
            if result:
                return result
        return []

    def collect_for_symbol(self, symbol: str, start_date: str, end_date: str) -> dict[str, Any]:
        normalized = normalize_symbol(symbol)
        cache_key = f"{normalized}_{start_date}_{end_date}"
        if cached_bundle := self._cache.get_market_data_bundle(cache_key):
            return cached_bundle

        bundle = {
            "symbol": normalized,
            "start_date": start_date,
            "end_date": end_date,
            "prices": self._call_chain(normalized, "prices", "get_prices", normalized, start_date, end_date),
            "financial_metrics": self._call_chain(
                normalized,
                "financial_metrics",
                "get_financial_metrics",
                normalized,
                end_date,
                period="ttm",
                limit=10,
            ),
            "company_news": self._call_chain(
                normalized,
                "news",
                "get_company_news",
                normalized,
                end_date,
                start_date=start_date,
                limit=1000,
            ),
            "insider_trades": self._call_chain(
                normalized,
                "insider_trades",
                "get_insider_trades",
                normalized,
                end_date,
                start_date=start_date,
                limit=1000,
            ),
        }
        self._cache.set_market_data_bundle(cache_key, bundle)
        return bundle
