from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pandas as pd

from src.data.models import Price
from src.market_data.providers.base import BaseMarketDataProvider
from src.market_data.symbols import normalize_symbol

try:
    import akshare as ak  # type: ignore
except ImportError:
    def _missing_dependency(*_args, **_kwargs):
        raise RuntimeError("akshare is required for CNAkshareProvider")

    ak = SimpleNamespace(
        stock_zh_a_hist=_missing_dependency,
        stock_zh_a_spot_em=_missing_dependency,
    )


class CNAkshareProvider(BaseMarketDataProvider):
    @property
    def name(self) -> str:
        return "cn_akshare"

    @staticmethod
    def _normalize_code(symbol: str) -> str:
        return normalize_symbol(symbol).split(".")[0]

    @staticmethod
    def _normalize_hist_frame(dataframe: pd.DataFrame) -> pd.DataFrame:
        if dataframe is None or dataframe.empty:
            return pd.DataFrame()

        column_map = {
            "日期": "time",
            "date": "time",
            "Date": "time",
            "开盘": "open",
            "open": "open",
            "Open": "open",
            "收盘": "close",
            "close": "close",
            "Close": "close",
            "最高": "high",
            "high": "high",
            "High": "high",
            "最低": "low",
            "low": "low",
            "Low": "low",
            "成交量": "volume",
            "volume": "volume",
            "Volume": "volume",
        }
        frame = dataframe.rename(columns=column_map).copy()
        required_columns = ["time", "open", "close", "high", "low", "volume"]
        missing_columns = [column for column in required_columns if column not in frame.columns]
        if missing_columns:
            raise ValueError(f"AkShare price dataframe missing columns: {missing_columns}")

        frame = frame[required_columns]
        frame["time"] = pd.to_datetime(frame["time"], errors="coerce").dt.strftime("%Y-%m-%d")
        for column in ("open", "close", "high", "low", "volume"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = frame.dropna(subset=required_columns).sort_values("time").reset_index(drop=True)
        return frame

    def get_prices(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        adjust: str | None = None,
    ) -> list[Price]:
        if interval != "1d":
            raise ValueError(f"CNAkshareProvider does not support interval {interval!r}")
        dataframe = ak.stock_zh_a_hist(
            symbol=self._normalize_code(symbol),
            period="daily",
            start_date=start_date.replace("-", ""),
            end_date=end_date.replace("-", ""),
            adjust=adjust or "",
        )
        frame = self._normalize_hist_frame(dataframe)
        return [
            Price(
                open=float(row.open),
                close=float(row.close),
                high=float(row.high),
                low=float(row.low),
                volume=int(row.volume),
                time=row.time,
            )
            for row in frame.itertuples(index=False)
        ]

    def search_securities(self, query: str) -> list[dict[str, Any]]:
        try:
            dataframe = ak.stock_zh_a_spot_em()
        except Exception:
            return []
        if dataframe is None or dataframe.empty:
            return []

        code_column = "代码" if "代码" in dataframe.columns else "symbol"
        name_column = "名称" if "名称" in dataframe.columns else "name"
        if code_column not in dataframe.columns or name_column not in dataframe.columns:
            return []

        normalized_query = query.strip().lower()
        filtered = dataframe[
            dataframe[code_column].astype(str).str.lower().str.contains(normalized_query)
            | dataframe[name_column].astype(str).str.lower().str.contains(normalized_query)
        ].head(20)

        items = []
        for _, row in filtered.iterrows():
            code = str(row.get(code_column))
            symbol = normalize_symbol(code)
            items.append(
                {
                    "symbol": symbol,
                    "name": str(row.get(name_column)),
                    "market": symbol.split(".")[-1],
                }
            )
        return items

    def get_realtime_quotes(self, symbols: list[str]) -> dict[str, dict[str, Any]]:
        try:
            dataframe = ak.stock_zh_a_spot_em()
        except Exception:
            return {}
        if dataframe is None or dataframe.empty:
            return {}

        code_column = "代码" if "代码" in dataframe.columns else "symbol"
        price_column = "最新价" if "最新价" in dataframe.columns else "price"
        open_column = "今开" if "今开" in dataframe.columns else "open"
        high_column = "最高" if "最高" in dataframe.columns else "high"
        low_column = "最低" if "最低" in dataframe.columns else "low"
        prev_close_column = "昨收" if "昨收" in dataframe.columns else "previous_close"
        volume_column = "成交量" if "成交量" in dataframe.columns else "volume"

        if code_column not in dataframe.columns:
            return {}

        wanted_codes = {self._normalize_code(symbol): normalize_symbol(symbol) for symbol in symbols}
        filtered = dataframe[dataframe[code_column].astype(str).isin(wanted_codes.keys())]

        result: dict[str, dict[str, Any]] = {}
        for _, row in filtered.iterrows():
            code = str(row.get(code_column))
            symbol = wanted_codes.get(code)
            if symbol is None:
                continue
            result[symbol] = {
                "symbol": symbol,
                "price": _safe_number(row.get(price_column)),
                "open": _safe_number(row.get(open_column)),
                "high": _safe_number(row.get(high_column)),
                "low": _safe_number(row.get(low_column)),
                "previous_close": _safe_number(row.get(prev_close_column)),
                "volume": _safe_number(row.get(volume_column)),
                "source": self.name,
            }
        return result


def _safe_number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
