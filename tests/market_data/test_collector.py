from src.data.models import Price
from src.market_data.collector import MarketDataCollector


def test_collector_reuses_cached_bundle():
    class StubProvider:
        name = "cn_akshare"

        def __init__(self):
            self.calls = 0

        def get_prices(self, *_args, **_kwargs):
            self.calls += 1
            return [Price(open=1, close=2, high=3, low=1, volume=10, time="2024-01-02")]

        def get_financial_metrics(self, *_args, **_kwargs):
            return []

        def get_company_news(self, *_args, **_kwargs):
            return []

        def get_insider_trades(self, *_args, **_kwargs):
            return []

    stub = StubProvider()
    collector = MarketDataCollector(provider_overrides={"cn_akshare": stub})

    collector.collect_for_symbol("600519.SH", "2024-01-01", "2024-01-31")
    collector.collect_for_symbol("600519.SH", "2024-01-01", "2024-01-31")

    assert stub.calls == 1
