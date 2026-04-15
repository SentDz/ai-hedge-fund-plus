import pandas as pd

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
