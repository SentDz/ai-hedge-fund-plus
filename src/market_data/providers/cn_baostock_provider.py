from __future__ import annotations

from contextlib import contextmanager
from io import StringIO
from types import SimpleNamespace
from typing import Any
import contextlib

import pandas as pd

from src.data.models import Price
from src.market_data.providers.base import BaseMarketDataProvider
from src.market_data.symbols import normalize_symbol

try:
    import baostock as bs  # type: ignore
except ImportError:
    def _missing_dependency(*_args, **_kwargs):
        raise RuntimeError("baostock is required for CNBaoStockProvider")

    bs = SimpleNamespace(
        login=_missing_dependency,
        logout=lambda: None,
        query_history_k_data_plus=_missing_dependency,
    )


class CNBaoStockProvider(BaseMarketDataProvider):
    @property
    def name(self) -> str:
        return "cn_baostock"

    @staticmethod
    def _normalize_code(symbol: str) -> str:
        normalized = normalize_symbol(symbol)
        code, market = normalized.split(".")
        return f"{market.lower()}.{code}"

    @contextmanager
    def _session(self):
        with contextlib.redirect_stdout(StringIO()):
            login_result = bs.login()
        if getattr(login_result, "error_code", "1") != "0":
            raise RuntimeError(f"BaoStock login failed: {getattr(login_result, 'error_msg', 'unknown error')}")
        try:
            yield bs
        finally:
            with contextlib.redirect_stdout(StringIO()):
                bs.logout()

    def get_prices(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        adjust: str | None = None,
    ) -> list[Price]:
        if interval != "1d":
            raise ValueError(f"CNBaoStockProvider does not support interval {interval!r}")
        with self._session() as session:
            result = session.query_history_k_data_plus(
                self._normalize_code(symbol),
                "date,open,high,low,close,volume",
                start_date=start_date,
                end_date=end_date,
                frequency="d",
                adjustflag="2" if adjust == "qfq" else "1" if adjust == "hfq" else "3",
            )
            if getattr(result, "error_code", "1") != "0":
                return []

            rows = []
            while result.next():
                rows.append(result.get_row_data())

        if not rows:
            return []

        frame = pd.DataFrame(rows, columns=result.fields)
        for column in ("open", "high", "low", "close", "volume"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame["date"] = pd.to_datetime(frame["date"], errors="coerce").dt.strftime("%Y-%m-%d")
        frame = frame.dropna(subset=["date", "open", "high", "low", "close", "volume"]).sort_values("date")

        return [
            Price(
                open=float(row.open),
                close=float(row.close),
                high=float(row.high),
                low=float(row.low),
                volume=int(row.volume),
                time=row.date,
            )
            for row in frame.itertuples(index=False)
        ]
