from __future__ import annotations

import logging
import os
import time

import requests

from src.data.cache import get_cache
from src.data.models import (
    CompanyNews,
    CompanyNewsResponse,
    FinancialMetrics,
    FinancialMetricsResponse,
    InsiderTrade,
    InsiderTradeResponse,
    Price,
    PriceResponse,
)
from src.market_data.providers.base import BaseMarketDataProvider

logger = logging.getLogger(__name__)
cache = get_cache()


def _make_api_request(url: str, headers: dict, method: str = "GET", json_data: dict | None = None, max_retries: int = 3) -> requests.Response:
    for attempt in range(max_retries + 1):
        if method.upper() == "POST":
            response = requests.post(url, headers=headers, json=json_data)
        else:
            response = requests.get(url, headers=headers)

        if response.status_code == 429 and attempt < max_retries:
            time.sleep(60 + (30 * attempt))
            continue

        return response


class FinancialDatasetsProvider(BaseMarketDataProvider):
    @property
    def name(self) -> str:
        return "financial_datasets"

    @staticmethod
    def _headers() -> dict[str, str]:
        api_key = os.environ.get("FINANCIAL_DATASETS_API_KEY")
        return {"X-API-KEY": api_key} if api_key else {}

    def get_prices(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        adjust: str | None = None,
    ) -> list[Price]:
        if interval != "1d":
            raise ValueError(f"FinancialDatasetsProvider does not support interval {interval!r}")
        cache_key = f"{symbol}_{start_date}_{end_date}"
        if cached_data := cache.get_prices(cache_key):
            return [Price(**price) for price in cached_data]

        url = (
            "https://api.financialdatasets.ai/prices/"
            f"?ticker={symbol}&interval=day&interval_multiplier=1&start_date={start_date}&end_date={end_date}"
        )
        response = _make_api_request(url, self._headers())
        if response.status_code != 200:
            return []

        try:
            prices = PriceResponse(**response.json()).prices
        except Exception as exc:
            logger.warning("Failed to parse financial datasets prices for %s: %s", symbol, exc)
            return []

        if prices:
            cache.set_prices(cache_key, [price.model_dump() for price in prices])
        return prices

    def get_financial_metrics(
        self,
        symbol: str,
        end_date: str,
        period: str = "ttm",
        limit: int = 10,
    ) -> list[FinancialMetrics]:
        cache_key = f"{symbol}_{period}_{end_date}_{limit}"
        if cached_data := cache.get_financial_metrics(cache_key):
            return [FinancialMetrics(**metric) for metric in cached_data]

        url = (
            "https://api.financialdatasets.ai/financial-metrics/"
            f"?ticker={symbol}&report_period_lte={end_date}&limit={limit}&period={period}"
        )
        response = _make_api_request(url, self._headers())
        if response.status_code != 200:
            return []

        try:
            metrics = FinancialMetricsResponse(**response.json()).financial_metrics
        except Exception as exc:
            logger.warning("Failed to parse financial metrics for %s: %s", symbol, exc)
            return []

        if metrics:
            cache.set_financial_metrics(cache_key, [metric.model_dump() for metric in metrics])
        return metrics

    def get_company_news(
        self,
        symbol: str,
        end_date: str,
        start_date: str | None = None,
        limit: int = 1000,
    ) -> list[CompanyNews]:
        cache_key = f"{symbol}_{start_date or 'none'}_{end_date}_{limit}"
        if cached_data := cache.get_company_news(cache_key):
            return [CompanyNews(**news) for news in cached_data]

        url = f"https://api.financialdatasets.ai/news/?ticker={symbol}&end_date={end_date}&limit={limit}"
        if start_date:
            url += f"&start_date={start_date}"

        response = _make_api_request(url, self._headers())
        if response.status_code != 200:
            return []

        try:
            news = CompanyNewsResponse(**response.json()).news
        except Exception as exc:
            logger.warning("Failed to parse news for %s: %s", symbol, exc)
            return []

        if news:
            cache.set_company_news(cache_key, [item.model_dump() for item in news])
        return news

    def get_insider_trades(
        self,
        symbol: str,
        end_date: str,
        start_date: str | None = None,
        limit: int = 1000,
    ) -> list[InsiderTrade]:
        cache_key = f"{symbol}_{start_date or 'none'}_{end_date}_{limit}"
        if cached_data := cache.get_insider_trades(cache_key):
            return [InsiderTrade(**trade) for trade in cached_data]

        url = f"https://api.financialdatasets.ai/insider-trades/?ticker={symbol}&filing_date_lte={end_date}&limit={limit}"
        if start_date:
            url += f"&filing_date_gte={start_date}"

        response = _make_api_request(url, self._headers())
        if response.status_code != 200:
            return []

        try:
            trades = InsiderTradeResponse(**response.json()).insider_trades
        except Exception as exc:
            logger.warning("Failed to parse insider trades for %s: %s", symbol, exc)
            return []

        if trades:
            cache.set_insider_trades(cache_key, [trade.model_dump() for trade in trades])
        return trades
