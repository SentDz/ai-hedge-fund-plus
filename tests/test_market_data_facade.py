from src.data.models import Price
from src.tools import api


def test_get_prices_routes_cn_symbols_to_market_data(monkeypatch):
    monkeypatch.setattr(
        api,
        "_get_market_data_prices",
        lambda *_args, **_kwargs: [
            Price(open=1, close=2, high=3, low=1, volume=10, time="2024-01-02")
        ],
    )

    prices = api.get_prices("600519.SH", "2024-01-01", "2024-01-31")

    assert prices[0].close == 2
