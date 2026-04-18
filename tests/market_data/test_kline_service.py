from src.data.models import Price
from src.market_data.kline_service import build_kline_payload


def test_build_kline_payload_uses_only_approved_akshare_source(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.kline_service.get_prices_for_symbol_with_source",
        lambda *_args, **_kwargs: (
            [Price(open=10, close=11, high=12, low=9, volume=100, time="2024-01-03")],
            "cn_akshare",
        ),
    )

    payload = build_kline_payload("600519.SH", "2024-01-01", "2024-01-31", interval="1d")

    assert payload["source"] == "cn_akshare"
    assert payload["adjust"] == "qfq"
    assert payload["candles"][0]["close"] == 11


def test_build_kline_payload_rejects_non_approved_source(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.kline_service.get_prices_for_symbol_with_source",
        lambda *_args, **_kwargs: (
            [Price(open=10, close=11, high=12, low=9, volume=100, time="2024-01-03")],
            "cn_baostock",
        ),
    )

    try:
        build_kline_payload("600519.SH", "2024-01-01", "2024-01-31", interval="1d")
    except ValueError as exc:
        assert "not approved" in str(exc)
    else:
        raise AssertionError("Expected strict source rejection")
