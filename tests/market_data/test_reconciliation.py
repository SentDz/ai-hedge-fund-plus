from src.market_data.reconciliation import reconcile_ohlcv_row


def test_reconcile_ohlcv_row_accepts_matching_values():
    primary = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.0, "volume": 1000}
    baseline = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.0, "volume": 1000}

    result = reconcile_ohlcv_row(primary, baseline)

    assert result["passed"] is True
    assert result["diffs"] == {}


def test_reconcile_ohlcv_row_rejects_large_close_difference():
    primary = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.6, "volume": 1000}
    baseline = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.0, "volume": 1000}

    result = reconcile_ohlcv_row(primary, baseline)

    assert result["passed"] is False
    assert "close" in result["diffs"]
