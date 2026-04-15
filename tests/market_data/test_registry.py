from src.market_data.interface import get_provider_chain


def test_cn_prices_use_cn_chain_first():
    assert get_provider_chain("600519.SH", "prices")[:3] == [
        "cn_akshare",
        "cn_baostock",
        "financial_datasets",
    ]


def test_non_cn_prices_stay_on_default_chain():
    assert get_provider_chain("AAPL", "prices") == ["financial_datasets"]
