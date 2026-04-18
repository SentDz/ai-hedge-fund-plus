import pandas as pd
import pytest
import requests

from src.market_data.providers.cn_akshare_provider import (
    CNAkshareProvider,
    bypass_system_proxy_for_akshare,
)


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


def test_akshare_daily_prices_fall_back_to_sina_when_eastmoney_unavailable(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist",
        lambda **_: (_ for _ in ()).throw(ConnectionError("eastmoney unavailable")),
    )
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_daily",
        lambda **kwargs: pd.DataFrame(
            [
                {
                    "date": "2024-01-02",
                    "open": 10,
                    "high": 12,
                    "low": 9,
                    "close": 11,
                    "volume": 100,
                },
                {
                    "date": "2024-01-03",
                    "open": 11,
                    "high": 13,
                    "low": 10,
                    "close": 12,
                    "volume": 120,
                },
            ]
        ),
    )

    prices = CNAkshareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31")

    assert len(prices) == 2
    assert prices[0].time == "2024-01-02"
    assert prices[1].close == 12.0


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


def test_akshare_monthly_sina_fallback_uses_last_trading_day_as_bucket_label(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist",
        lambda **_: (_ for _ in ()).throw(ConnectionError("eastmoney unavailable")),
    )
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_daily",
        lambda **kwargs: pd.DataFrame(
            [
                {
                    "date": "2024-04-01",
                    "open": 10,
                    "high": 12,
                    "low": 9,
                    "close": 11,
                    "volume": 100,
                },
                {
                    "date": "2024-04-18",
                    "open": 11,
                    "high": 13,
                    "low": 10,
                    "close": 12,
                    "volume": 120,
                },
            ]
        ),
    )

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-04-01",
        "2024-04-18",
        interval="1M",
        adjust="qfq",
    )

    assert len(prices) == 1
    assert prices[0].time == "2024-04-18"
    assert prices[0].close == 12.0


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


def test_akshare_minute_prices_fall_back_to_sina_when_eastmoney_unavailable(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist_min_em",
        lambda **_: (_ for _ in ()).throw(ConnectionError("eastmoney minute unavailable")),
    )
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_minute",
        lambda **kwargs: pd.DataFrame(
            [
                {
                    "day": "2024-01-03 09:35:00",
                    "open": 10,
                    "high": 12,
                    "low": 9,
                    "close": 11,
                    "volume": 100,
                },
                {
                    "day": "2024-01-03 09:40:00",
                    "open": 11,
                    "high": 13,
                    "low": 10,
                    "close": 12,
                    "volume": 120,
                },
            ]
        ),
    )

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-03",
        "2024-01-03",
        interval="5m",
        adjust=None,
    )

    assert len(prices) == 2
    assert prices[0].time == "2024-01-03 09:35:00"
    assert prices[1].close == 12.0


def test_akshare_provider_rejects_unknown_interval():
    with pytest.raises(ValueError, match="Unsupported interval"):
        CNAkshareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31", interval="2h")


def test_akshare_search_securities_with_expected_chinese_columns(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_spot_em",
        lambda: pd.DataFrame(
            [
                {"浠ｇ爜": "600519", "鍚嶇О": "璐靛窞鑼呭彴"},
                {"浠ｇ爜": "000001", "鍚嶇О": "骞冲畨閾惰"},
            ]
        ),
    )

    results = CNAkshareProvider().search_securities("6005")

    assert len(results) == 1
    assert results[0]["symbol"] == "600519.SH"
    assert results[0]["name"] == "璐靛窞鑼呭彴"
    assert results[0]["market"] == "SH"


def test_akshare_realtime_quotes_with_expected_chinese_columns(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_spot_em",
        lambda: pd.DataFrame(
            [
                {
                    "浠ｇ爜": "600519",
                    "鏈€鏂颁环": 100.5,
                    "浠婂紑": 99.0,
                    "鏈€楂?": 101.0,
                    "鏈€浣?": 98.5,
                    "鏄ㄦ敹": 98.0,
                    "鎴愪氦閲?": 123456.0,
                }
            ]
        ),
    )

    quotes = CNAkshareProvider().get_realtime_quotes(["600519.SH"])

    assert "600519.SH" in quotes
    assert quotes["600519.SH"]["price"] == 100.5
    assert quotes["600519.SH"]["open"] == 99.0
    assert quotes["600519.SH"]["high"] == 101.0
    assert quotes["600519.SH"]["low"] == 98.5
    assert quotes["600519.SH"]["previous_close"] == 98.0
    assert quotes["600519.SH"]["volume"] == 123456.0


def test_akshare_realtime_quotes_fall_back_to_sina_when_eastmoney_unavailable(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_spot_em",
        lambda: (_ for _ in ()).throw(ConnectionError("eastmoney unavailable")),
    )

    class _Response:
        text = (
            'var hq_str_sz300750="宁德时代,455.960,453.980,444.200,457.640,441.010,444.200,444.220,36535848,'
            '16290232435.500,1327,444.200,300,444.190,2026-04-17,15:35:45,00,";\n'
        )
        encoding = "gbk"

    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.requests.get",
        lambda *args, **kwargs: _Response(),
    )

    quotes = CNAkshareProvider().get_realtime_quotes(["300750.SZ"])

    assert quotes["300750.SZ"]["symbol"] == "300750.SZ"
    assert quotes["300750.SZ"]["price"] == 444.2
    assert quotes["300750.SZ"]["open"] == 455.96
    assert quotes["300750.SZ"]["high"] == 457.64
    assert quotes["300750.SZ"]["low"] == 441.01
    assert quotes["300750.SZ"]["previous_close"] == 453.98
    assert quotes["300750.SZ"]["volume"] == 36535848.0
    assert quotes["300750.SZ"]["source"] == "cn_sina"


def test_akshare_financial_metrics_map_real_cn_fields(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_financial_abstract_new_ths",
        lambda **_: pd.DataFrame(
            [
                {"report_date": "2025-12-31", "metric_name": "sale_gross_margin", "value": 55.5},
                {"report_date": "2025-12-31", "metric_name": "sale_net_interest_ratio", "value": 22.3},
                {"report_date": "2025-12-31", "metric_name": "index_weighted_avg_roe", "value": 18.2},
                {"report_date": "2025-12-31", "metric_name": "current_ratio", "value": 1.8},
                {"report_date": "2025-12-31", "metric_name": "quick_ratio", "value": 1.5},
                {"report_date": "2025-12-31", "metric_name": "assets_debt_ratio", "value": 43.5},
                {"report_date": "2025-12-31", "metric_name": "equity_ratio", "value": 0.76},
                {
                    "report_date": "2025-12-31",
                    "metric_name": "calculate_operating_income_total_yoy_growth_ratio",
                    "value": 12.5,
                },
                {
                    "report_date": "2025-12-31",
                    "metric_name": "calculate_parent_holder_net_profit_yoy_growth_ratio",
                    "value": 16.8,
                },
                {"report_date": "2025-12-31", "metric_name": "basic_eps", "value": 3.21},
                {"report_date": "2025-12-31", "metric_name": "calc_per_net_assets", "value": 14.6},
                {"report_date": "2025-12-31", "metric_name": "inventory_turnover_ratio", "value": 2.1},
                {"report_date": "2025-12-31", "metric_name": "receive_accounts_turnover_days", "value": 38.0},
                {"report_date": "2025-12-31", "metric_name": "business_cycle", "value": 91.0},
                {"report_date": "2025-09-30", "metric_name": "sale_gross_margin", "value": 53.1},
                {"report_date": "2025-09-30", "metric_name": "basic_eps", "value": 2.42},
            ]
        ),
    )
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_individual_info_em",
        lambda **_: pd.DataFrame(
            [
                {"item": "总市值", "value": 9876543210.0},
                {"item": "股票简称", "value": "宁德时代"},
            ]
        ),
    )

    metrics = CNAkshareProvider().get_financial_metrics(
        "300750.SZ",
        "2026-04-18",
        period="ttm",
        limit=2,
    )

    assert len(metrics) == 2
    assert metrics[0].ticker == "300750.SZ"
    assert metrics[0].report_period == "2025-12-31"
    assert metrics[0].period == "report"
    assert metrics[0].currency == "CNY"
    assert metrics[0].market_cap == 9876543210.0
    assert metrics[0].gross_margin == pytest.approx(0.555)
    assert metrics[0].net_margin == pytest.approx(0.223)
    assert metrics[0].return_on_equity == pytest.approx(0.182)
    assert metrics[0].current_ratio == pytest.approx(1.8)
    assert metrics[0].quick_ratio == pytest.approx(1.5)
    assert metrics[0].debt_to_assets == pytest.approx(0.435)
    assert metrics[0].debt_to_equity == pytest.approx(0.76)
    assert metrics[0].revenue_growth == pytest.approx(0.125)
    assert metrics[0].earnings_growth == pytest.approx(0.168)
    assert metrics[0].earnings_per_share == pytest.approx(3.21)
    assert metrics[0].book_value_per_share == pytest.approx(14.6)
    assert metrics[0].inventory_turnover == pytest.approx(2.1)
    assert metrics[0].days_sales_outstanding == pytest.approx(38.0)
    assert metrics[0].operating_cycle == pytest.approx(91.0)
    assert metrics[1].report_period == "2025-09-30"


def test_akshare_company_news_filters_and_limits_rows(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_news_em",
        lambda **_: pd.DataFrame(
            [
                {
                    "新闻标题": "最新新闻",
                    "新闻内容": "内容1",
                    "发布时间": "2026-04-18 09:30:00",
                    "文章来源": "证券时报",
                    "新闻链接": "https://example.com/news-1",
                },
                {
                    "新闻标题": "窗口内新闻",
                    "新闻内容": "内容2",
                    "发布时间": "2026-04-12 10:00:00",
                    "文章来源": "财联社",
                    "新闻链接": "https://example.com/news-2",
                },
                {
                    "新闻标题": "过期新闻",
                    "新闻内容": "内容3",
                    "发布时间": "2026-03-30 10:00:00",
                    "文章来源": "界面新闻",
                    "新闻链接": "https://example.com/news-3",
                },
            ]
        ),
    )

    news = CNAkshareProvider().get_company_news(
        "300750.SZ",
        "2026-04-18",
        start_date="2026-04-10",
        limit=2,
    )

    assert [item.title for item in news] == ["最新新闻", "窗口内新闻"]
    assert news[0].ticker == "300750.SZ"
    assert news[0].source == "证券时报"
    assert news[0].url == "https://example.com/news-1"
    assert news[0].date == "2026-04-18 09:30:00"


def test_akshare_management_change_maps_to_real_sidebar_items(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_management_change_ths",
        lambda **_: pd.DataFrame(
            [
                {
                    "变动日期": "2026-04-17",
                    "变动人": "张三",
                    "与公司高管关系": "董事、高管",
                    "变动数量": "增持1.50万",
                    "交易均价": 23.5,
                    "剩余股数": "12.30万",
                    "股份变动途径": "竞价交易",
                },
                {
                    "变动日期": "2026-03-01",
                    "变动人": "李四",
                    "与公司高管关系": "监事",
                    "变动数量": "减持2000",
                    "交易均价": 20.0,
                    "剩余股数": "0",
                    "股份变动途径": "大宗交易",
                },
            ]
        ),
    )
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_individual_info_em",
        lambda **_: pd.DataFrame([{"item": "股票简称", "value": "宁德时代"}]),
    )

    trades = CNAkshareProvider().get_insider_trades(
        "300750.SZ",
        "2026-04-18",
        start_date="2026-04-01",
        limit=5,
    )

    assert len(trades) == 1
    assert trades[0].ticker == "300750.SZ"
    assert trades[0].issuer == "宁德时代"
    assert trades[0].name == "张三"
    assert trades[0].title == "董事、高管"
    assert trades[0].is_board_director is True
    assert trades[0].transaction_date == "2026-04-17"
    assert trades[0].transaction_shares == pytest.approx(15000.0)
    assert trades[0].transaction_price_per_share == pytest.approx(23.5)
    assert trades[0].transaction_value == pytest.approx(352500.0)
    assert trades[0].shares_owned_after_transaction == pytest.approx(123000.0)
    assert trades[0].security_title == "竞价交易"
    assert trades[0].filing_date == "2026-04-17"


def test_akshare_bypass_system_proxy_for_eastmoney_hosts(monkeypatch):
    monkeypatch.delenv("NO_PROXY", raising=False)

    baseline = requests.utils.get_environ_proxies("https://push2his.eastmoney.com/api/test")
    assert baseline["https"] == "http://127.0.0.1:7897"

    with bypass_system_proxy_for_akshare():
        bypassed = requests.utils.get_environ_proxies("https://push2his.eastmoney.com/api/test")
        assert bypassed == {}

    restored = requests.utils.get_environ_proxies("https://push2his.eastmoney.com/api/test")
    assert restored["https"] == "http://127.0.0.1:7897"


@pytest.mark.parametrize(
    ("interval", "expected_period"),
    [("1m", "1"), ("15m", "15"), ("30m", "30"), ("60m", "60")],
)
def test_akshare_minute_interval_mappings(monkeypatch, interval, expected_period):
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

    CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-03",
        "2024-01-03",
        interval=interval,
        adjust=None,
    )

    assert captured["period"] == expected_period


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
