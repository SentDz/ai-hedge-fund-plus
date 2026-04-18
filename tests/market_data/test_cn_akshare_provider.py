import pandas as pd
import pytest

from src.market_data.providers.cn_akshare_provider import CNAkshareProvider


def test_akshare_prices_map_dataframe_to_price_models(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist",
        lambda **_: pd.DataFrame(
            [
                {"日期": "2024-01-02", "开盘": 10, "收盘": 11, "最高": 12, "最低": 9, "成交量": 100},
            ]
        ),
    )

    prices = CNAkshareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31")

    assert prices[0].close == 11
    assert prices[0].volume == 100
    assert prices[0].time == "2024-01-02"


def test_akshare_weekly_prices_use_hist_endpoint(monkeypatch):
    captured = {}

    def _stub_hist(**kwargs):
        captured.update(kwargs)
        return pd.DataFrame(
            [
                {
                    "\u65e5\u671f": "2024-01-05",
                    "\u5f00\u76d8": 10,
                    "\u6536\u76d8": 11,
                    "\u6700\u9ad8": 12,
                    "\u6700\u4f4e": 9,
                    "\u6210\u4ea4\u91cf": 100,
                }
            ]
        )

    monkeypatch.setattr("src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist", _stub_hist)

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-01",
        "2024-01-31",
        interval="1w",
        adjust="qfq",
    )

    assert captured == {
        "symbol": "600519",
        "period": "weekly",
        "start_date": "20240101",
        "end_date": "20240131",
        "adjust": "qfq",
    }
    assert prices[0].time == "2024-01-05"
    assert prices[0].close == 11.0


def test_akshare_monthly_prices_use_hist_endpoint(monkeypatch):
    captured = {}

    def _stub_hist(**kwargs):
        captured.update(kwargs)
        return pd.DataFrame(
            [
                {
                    "\u65e5\u671f": "2024-01-31",
                    "\u5f00\u76d8": 10,
                    "\u6536\u76d8": 11,
                    "\u6700\u9ad8": 12,
                    "\u6700\u4f4e": 9,
                    "\u6210\u4ea4\u91cf": 100,
                }
            ]
        )

    monkeypatch.setattr("src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist", _stub_hist)

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-01",
        "2024-01-31",
        interval="1M",
        adjust="hfq",
    )

    assert captured == {
        "symbol": "600519",
        "period": "monthly",
        "start_date": "20240101",
        "end_date": "20240131",
        "adjust": "hfq",
    }
    assert prices[0].time == "2024-01-31"
    assert prices[0].close == 11.0


def test_akshare_minute_prices_use_hist_min_endpoint(monkeypatch):
    captured = {}

    def _stub_hist_min(**kwargs):
        captured.update(kwargs)
        return pd.DataFrame(
            [
                {
                    "\u65f6\u95f4": "2024-01-03 09:35:00",
                    "\u5f00\u76d8": 10,
                    "\u6536\u76d8": 11,
                    "\u6700\u9ad8": 12,
                    "\u6700\u4f4e": 9,
                    "\u6210\u4ea4\u91cf": 100,
                }
            ]
        )

    monkeypatch.setattr("src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist_min_em", _stub_hist_min)

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-03",
        "2024-01-03",
        interval="5m",
        adjust=None,
    )

    assert captured == {
        "symbol": "600519",
        "start_date": "2024-01-03 00:00:00",
        "end_date": "2024-01-03 23:59:59",
        "period": "5",
        "adjust": "",
    }
    assert prices[0].time == "2024-01-03 09:35:00"
    assert prices[0].volume == 100


def test_akshare_provider_rejects_unknown_interval():
    with pytest.raises(ValueError, match="Unsupported interval"):
        CNAkshareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31", interval="2h")


@pytest.mark.parametrize("interval", ["1d", "5m"])
def test_akshare_filters_invalid_timestamps_before_price_model(monkeypatch, interval):
    if interval == "1d":
        monkeypatch.setattr(
            "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist",
            lambda **_: pd.DataFrame(
                [
                    {
                        "\u65e5\u671f": "not-a-time",
                        "\u5f00\u76d8": 9,
                        "\u6536\u76d8": 10,
                        "\u6700\u9ad8": 11,
                        "\u6700\u4f4e": 8,
                        "\u6210\u4ea4\u91cf": 90,
                    },
                    {
                        "\u65e5\u671f": "2024-01-03",
                        "\u5f00\u76d8": 10,
                        "\u6536\u76d8": 11,
                        "\u6700\u9ad8": 12,
                        "\u6700\u4f4e": 9,
                        "\u6210\u4ea4\u91cf": 100,
                    },
                ]
            ),
        )
    else:
        monkeypatch.setattr(
            "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist_min_em",
            lambda **_: pd.DataFrame(
                [
                    {
                        "\u65f6\u95f4": "not-a-time",
                        "\u5f00\u76d8": 9,
                        "\u6536\u76d8": 10,
                        "\u6700\u9ad8": 11,
                        "\u6700\u4f4e": 8,
                        "\u6210\u4ea4\u91cf": 90,
                    },
                    {
                        "\u65f6\u95f4": "2024-01-03 09:35:00",
                        "\u5f00\u76d8": 10,
                        "\u6536\u76d8": 11,
                        "\u6700\u9ad8": 12,
                        "\u6700\u4f4e": 9,
                        "\u6210\u4ea4\u91cf": 100,
                    },
                ]
            ),
        )

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-03",
        "2024-01-03",
        interval=interval,
        adjust=None,
    )

    assert len(prices) == 1
    assert prices[0].close == 11.0
    assert prices[0].volume == 100
