from __future__ import annotations

from src.market_data.interface import get_prices_for_symbol_with_source
from src.market_data.kline_source_policy import (
    APPROVED_KLINE_SOURCES,
    assert_kline_source_allowed,
)
from src.market_data.reconciliation import reconcile_ohlcv_row
from src.market_data.symbols import normalize_symbol

SUPPORTED_KLINE_INTERVALS = {"1d", "1w", "1M", "1m", "5m", "15m", "30m", "60m"}


def build_kline_payload(
    symbol: str,
    start_date: str,
    end_date: str,
    interval: str = "1d",
    adjust: str | None = "qfq",
    baseline_rows: list[dict] | None = None,
) -> dict:
    normalized = normalize_symbol(symbol)
    if interval not in SUPPORTED_KLINE_INTERVALS:
        raise ValueError(f"Unsupported K-line interval: {interval}")

    prices, source = get_prices_for_symbol_with_source(
        normalized,
        start_date,
        end_date,
        interval=interval,
        adjust=adjust,
        provider_names=sorted(APPROVED_KLINE_SOURCES),
        strict_source=True,
    )
    assert_kline_source_allowed(source)

    candles = [
        {
            "time": price.time,
            "open": price.open,
            "high": price.high,
            "low": price.low,
            "close": price.close,
            "volume": price.volume,
        }
        for price in prices
    ]

    if baseline_rows is not None:
        if len(baseline_rows) != len(candles):
            raise ValueError("K-line reconciliation failed due to row-count mismatch")
        for candle, baseline in zip(candles, baseline_rows):
            reconciliation = reconcile_ohlcv_row(candle, baseline)
            if not reconciliation["passed"]:
                raise ValueError("K-line reconciliation failed")

    return {
        "symbol": normalized,
        "interval": interval,
        "adjust": adjust,
        "source": source,
        "candles": candles,
    }
