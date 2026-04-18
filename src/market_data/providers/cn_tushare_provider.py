from __future__ import annotations

import os
from types import SimpleNamespace

import pandas as pd

from src.data.models import Price
from src.market_data.providers.base import BaseMarketDataProvider
from src.market_data.symbols import normalize_symbol

try:
    import tushare as ts  # type: ignore
except ImportError:
    def _missing_dependency(*_args, **_kwargs):
        raise RuntimeError("tushare is required for CNTushareProvider")

    ts = SimpleNamespace(
        set_token=_missing_dependency,
        pro_api=_missing_dependency,
        pro_bar=_missing_dependency,
    )


DAY_LEVEL_INTERVALS = {"1d", "1w", "1M"}
MINUTE_INTERVALS = {"1m", "5m", "15m", "30m", "60m"}


def read_tushare_token() -> str:
    return os.getenv("TUSHARE_TOKEN", "").strip()


def get_tushare_pro_client():
    token = read_tushare_token()
    if not token:
        raise RuntimeError("TUSHARE_TOKEN is required for approved K-line data")
    ts.set_token(token)
    return ts.pro_api()


def _to_tushare_date(value: str) -> str:
    return value.replace("-", "")


def _to_tushare_datetime(value: str) -> str:
    if " " in value:
        return value
    return f"{value} 00:00:00"


def _price_record(row: pd.Series, time_key: str = "trade_date", volume_key: str = "vol") -> Price:
    trade_time = str(row[time_key])
    if len(trade_time) == 8 and trade_time.isdigit():
        timestamp = pd.to_datetime(trade_time, format="%Y%m%d", errors="coerce")
    else:
        timestamp = pd.to_datetime(trade_time, errors="coerce")
    if pd.isna(timestamp):
        raise ValueError(f"Invalid Tushare trade time: {trade_time}")

    return Price(
        open=float(row["open"]),
        close=float(row["close"]),
        high=float(row["high"]),
        low=float(row["low"]),
        volume=int(float(row[volume_key])),
        time=timestamp.strftime("%Y-%m-%d" if time_key == "trade_date" else "%Y-%m-%d %H:%M:%S"),
    )


def normalize_tushare_prices(
    frame: pd.DataFrame | None,
    *,
    interval: str,
    adjust: str | None,
) -> list[Price]:
    if frame is None or frame.empty:
        return []

    working = frame.copy()

    if interval in DAY_LEVEL_INTERVALS and interval != "1d" and adjust:
        working = working.rename(
            columns={
                f"open_{adjust}": "open",
                f"high_{adjust}": "high",
                f"low_{adjust}": "low",
                f"close_{adjust}": "close",
            }
        )

    if interval in MINUTE_INTERVALS:
        required_columns = ["trade_time", "open", "high", "low", "close", "vol"]
        missing_columns = [column for column in required_columns if column not in working.columns]
        if missing_columns:
            raise ValueError(f"Tushare minute price dataframe missing columns: {missing_columns}")
        for column in ("open", "high", "low", "close", "vol"):
            working[column] = pd.to_numeric(working[column], errors="coerce")
        working = working.dropna(subset=required_columns).sort_values("trade_time").reset_index(drop=True)
        return [_price_record(row, time_key="trade_time") for _, row in working.iterrows()]

    required_columns = ["trade_date", "open", "high", "low", "close", "vol"]
    missing_columns = [column for column in required_columns if column not in working.columns]
    if missing_columns:
        raise ValueError(f"Tushare price dataframe missing columns: {missing_columns}")

    for column in ("open", "high", "low", "close", "vol"):
        working[column] = pd.to_numeric(working[column], errors="coerce")
    working = working.dropna(subset=required_columns).sort_values("trade_date").reset_index(drop=True)
    return [_price_record(row) for _, row in working.iterrows()]


class CNTushareProvider(BaseMarketDataProvider):
    @property
    def name(self) -> str:
        return "cn_tushare"

    def get_prices(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        adjust: str | None = None,
    ) -> list[Price]:
        pro = get_tushare_pro_client()
        normalized_symbol = normalize_symbol(symbol)

        if interval == "1d":
            if adjust is None:
                frame = pro.daily(
                    ts_code=normalized_symbol,
                    start_date=_to_tushare_date(start_date),
                    end_date=_to_tushare_date(end_date),
                )
            else:
                frame = ts.pro_bar(
                    ts_code=normalized_symbol,
                    adj=adjust,
                    start_date=_to_tushare_date(start_date),
                    end_date=_to_tushare_date(end_date),
                    freq="D",
                )
        elif interval in {"1w", "1M"}:
            if adjust is None:
                freq = "W" if interval == "1w" else "M"
                frame = ts.pro_bar(
                    ts_code=normalized_symbol,
                    start_date=_to_tushare_date(start_date),
                    end_date=_to_tushare_date(end_date),
                    freq=freq,
                )
            else:
                frame = pro.stk_week_month_adj(
                    ts_code=normalized_symbol,
                    start_date=_to_tushare_date(start_date),
                    end_date=_to_tushare_date(end_date),
                    freq="week" if interval == "1w" else "month",
                )
        elif interval in MINUTE_INTERVALS:
            if start_date == end_date:
                frame = pro.rt_min_daily(
                    ts_code=normalized_symbol,
                    freq=interval.replace("m", "MIN").upper(),
                )
            else:
                frame = pro.stk_mins(
                    ts_code=normalized_symbol,
                    freq=interval,
                    start_date=_to_tushare_datetime(start_date),
                    end_date=_to_tushare_datetime(end_date),
                )
        else:
            raise ValueError(f"Unsupported interval for provider: {interval}")

        return normalize_tushare_prices(frame, interval=interval, adjust=adjust)
