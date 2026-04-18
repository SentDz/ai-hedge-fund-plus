from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseMarketDataProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError

    def get_prices(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        adjust: str | None = None,
    ):
        return []

    def get_financial_metrics(self, symbol: str, end_date: str, period: str = "ttm", limit: int = 10):
        return []

    def get_company_news(self, symbol: str, end_date: str, start_date: str | None = None, limit: int = 1000):
        return []

    def get_insider_trades(self, symbol: str, end_date: str, start_date: str | None = None, limit: int = 1000):
        return []

    def search_securities(self, query: str) -> list[dict[str, Any]]:
        return []

    def get_realtime_quotes(self, symbols: list[str]) -> dict[str, dict[str, Any]]:
        return {}
