import pandas as pd

from src.market_data.providers.cn_tushare_provider import CNTushareProvider


def test_tushare_daily_prices_map_to_price_models(monkeypatch):
    class _StubPro:
        def daily(self, **_kwargs):
            return pd.DataFrame(
                [
                    {
                        "ts_code": "600519.SH",
                        "trade_date": "20240103",
                        "open": 10.0,
                        "high": 12.0,
                        "low": 9.0,
                        "close": 11.0,
                        "vol": 1000.0,
                    }
                ]
            )

    monkeypatch.setattr(
        "src.market_data.providers.cn_tushare_provider.get_tushare_pro_client",
        lambda: _StubPro(),
    )

    prices = CNTushareProvider().get_prices(
        "600519.SH",
        "2024-01-01",
        "2024-01-31",
        interval="1d",
        adjust=None,
    )

    assert prices[0].time == "2024-01-03"
    assert prices[0].close == 11.0
    assert prices[0].volume == 1000


def test_tushare_adjusted_weekly_prices_use_week_month_endpoint(monkeypatch):
    class _StubPro:
        def stk_week_month_adj(self, **_kwargs):
            return pd.DataFrame(
                [
                    {
                        "ts_code": "600519.SH",
                        "trade_date": "20240105",
                        "open_qfq": 10.0,
                        "high_qfq": 12.0,
                        "low_qfq": 9.0,
                        "close_qfq": 11.0,
                        "vol": 1000.0,
                    }
                ]
            )

    monkeypatch.setattr(
        "src.market_data.providers.cn_tushare_provider.get_tushare_pro_client",
        lambda: _StubPro(),
    )

    prices = CNTushareProvider().get_prices(
        "600519.SH",
        "2024-01-01",
        "2024-01-31",
        interval="1w",
        adjust="qfq",
    )

    assert prices[0].time == "2024-01-05"
    assert prices[0].close == 11.0


def test_tushare_provider_rejects_missing_token(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_tushare_provider.read_tushare_token",
        lambda: "",
    )

    try:
        CNTushareProvider().get_prices(
            "600519.SH",
            "2024-01-01",
            "2024-01-31",
            interval="1d",
            adjust=None,
        )
    except RuntimeError as exc:
        assert "TUSHARE_TOKEN" in str(exc)
    else:
        raise AssertionError("Expected missing token error")
