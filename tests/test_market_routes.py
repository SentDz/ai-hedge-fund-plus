from fastapi.testclient import TestClient

from app.backend.main import app
from app.backend.routes.market import get_realtime_quotes_payload


def test_market_kline_returns_akshare_source(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_kline_payload",
        lambda *_args, **_kwargs: {
            "symbol": "600519.SH",
            "interval": "1d",
            "adjust": "qfq",
            "source": "cn_akshare",
            "candles": [
                {
                    "time": "2024-01-02",
                    "open": 10,
                    "high": 12,
                    "low": 9,
                    "close": 11,
                    "volume": 100,
                }
            ],
        },
    )

    response = TestClient(app).get(
        "/market/kline",
        params={"symbol": "600519.SH", "start_date": "2024-01-01", "end_date": "2024-01-31"},
    )

    assert response.status_code == 200
    assert response.json()["candles"][0]["close"] == 11
    assert response.json()["source"] == "cn_akshare"
    assert response.json()["adjust"] == "qfq"


def test_market_stock_search_returns_matches(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_stock_search_payload",
        lambda *_args, **_kwargs: {
            "items": [{"symbol": "600519.SH", "name": "贵州茅台", "market": "SH"}]
        },
    )

    response = TestClient(app).get("/market/stock-search", params={"query": "600519"})

    assert response.status_code == 200
    assert response.json()["items"][0]["symbol"] == "600519.SH"


def test_market_realtime_quotes_returns_quotes(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_realtime_quotes_payload",
        lambda *_args, **_kwargs: {
            "quotes": {
                "600519.SH": {
                    "symbol": "600519.SH",
                    "price": 1688.0,
                    "open": 1670.0,
                    "high": 1690.0,
                    "low": 1668.0,
                    "previous_close": 1666.0,
                    "volume": 123456,
                    "source": "cn_akshare",
                }
            }
        },
    )

    response = TestClient(app).get("/market/realtime-quotes", params={"symbols": "600519.SH"})

    assert response.status_code == 200
    assert response.json()["quotes"]["600519.SH"]["price"] == 1688.0


def test_get_realtime_quotes_payload_accepts_provider_symbol_field(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_realtime_quotes",
        lambda *_args, **_kwargs: {
            "600519.SH": {
                "symbol": "600519.SH",
                "price": 1688.0,
                "open": 1670.0,
                "high": 1690.0,
                "low": 1668.0,
                "previous_close": 1666.0,
                "volume": 123456,
                "source": "cn_akshare",
            }
        },
    )

    payload = get_realtime_quotes_payload(["600519.SH"])

    assert payload["quotes"]["600519.SH"]["symbol"] == "600519.SH"
    assert payload["quotes"]["600519.SH"]["price"] == 1688.0


def test_market_kline_returns_502_when_provider_errors(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_kline_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("provider unavailable")),
    )

    response = TestClient(app, raise_server_exceptions=False).get(
        "/market/kline",
        params={"symbol": "600519.SH", "start_date": "2024-01-01", "end_date": "2024-01-31"},
    )

    assert response.status_code == 502
    assert "provider unavailable" in response.json()["detail"]


def test_market_kline_returns_502_when_no_approved_source_is_available(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_kline_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            ValueError("K-line source 'cn_baostock' is not approved for K-line rendering")
        ),
    )

    response = TestClient(app, raise_server_exceptions=False).get(
        "/market/kline",
        params={"symbol": "600519.SH", "start_date": "2024-01-01", "end_date": "2024-01-31"},
    )

    assert response.status_code == 502
    assert "not approved" in response.json()["detail"]
