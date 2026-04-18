from src.market_data.interface import get_provider_chain


def test_cn_prices_use_akshare_first():
    assert get_provider_chain("600519.SH", "prices") == [
        "cn_akshare",
        "cn_baostock",
        "financial_datasets",
    ]


def test_cn_realtime_and_search_use_akshare_only():
    assert get_provider_chain("600519.SH", "realtime_quotes") == ["cn_akshare"]
    assert get_provider_chain("600519.SH", "search") == ["cn_akshare"]
