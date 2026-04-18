from src.market_data.interface import get_provider_chain
from src.market_data.providers.registry import PROVIDER_REGISTRY, get_provider


def test_cn_prices_use_akshare_first():
    assert get_provider_chain("600519.SH", "prices") == [
        "cn_akshare",
        "cn_baostock",
        "financial_datasets",
    ]


def test_cn_realtime_and_search_use_akshare_only():
    assert get_provider_chain("600519.SH", "realtime_quotes") == ["cn_akshare"]
    assert get_provider_chain("600519.SH", "search") == ["cn_akshare"]


def test_registry_bootstraps_akshare_and_excludes_tushare():
    PROVIDER_REGISTRY.clear()

    akshare_provider = get_provider("cn_akshare")

    assert akshare_provider is not None
    assert akshare_provider.name == "cn_akshare"
    assert get_provider("cn_tushare") is None
