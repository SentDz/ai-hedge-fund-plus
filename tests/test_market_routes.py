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


def test_market_quotes_alias_returns_quotes(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_realtime_quotes_payload",
        lambda *_args, **_kwargs: {
            "quotes": {
                "300750.SZ": {
                    "symbol": "300750.SZ",
                    "price": 444.2,
                    "open": 455.96,
                    "high": 457.64,
                    "low": 441.01,
                    "previous_close": 453.98,
                    "volume": 36535848,
                    "source": "cn_sina",
                }
            }
        },
    )

    response = TestClient(app).get("/market/quotes", params={"symbols": "300750.SZ"})

    assert response.status_code == 200
    assert response.json()["quotes"]["300750.SZ"]["price"] == 444.2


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


def test_market_financial_metrics_returns_items(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_financial_metrics_payload",
        lambda *_args, **_kwargs: {
            "symbol": "600519.SH",
            "end_date": "2026-04-18",
            "period": "ttm",
            "limit": 4,
            "items": [
                {
                    "ticker": "600519.SH",
                    "report_period": "2025-12-31",
                    "period": "ttm",
                    "currency": "CNY",
                    "market_cap": 2100000000000.0,
                    "price_to_earnings_ratio": 28.5,
                    "price_to_book_ratio": 9.8,
                    "price_to_sales_ratio": 12.4,
                    "gross_margin": 0.91,
                    "operating_margin": 0.74,
                    "net_margin": 0.53,
                    "return_on_equity": 0.34,
                    "revenue_growth": 0.14,
                    "earnings_growth": 0.12,
                    "free_cash_flow_yield": 0.031,
                }
            ],
        },
    )

    response = TestClient(app).get(
        "/market/financial-metrics",
        params={"symbol": "600519.SH", "end_date": "2026-04-18", "period": "ttm", "limit": 4},
    )

    assert response.status_code == 200
    assert response.json()["symbol"] == "600519.SH"
    assert response.json()["items"][0]["currency"] == "CNY"
    assert response.json()["items"][0]["price_to_earnings_ratio"] == 28.5


def test_market_company_news_returns_items(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_company_news_payload",
        lambda *_args, **_kwargs: {
            "symbol": "600519.SH",
            "start_date": "2026-04-01",
            "end_date": "2026-04-18",
            "limit": 6,
            "items": [
                {
                    "ticker": "600519.SH",
                    "title": "贵州茅台一季度营收保持增长",
                    "author": "证券时报",
                    "source": "证券时报",
                    "date": "2026-04-18",
                    "url": "https://example.com/news/1",
                    "sentiment": "positive",
                }
            ],
        },
    )

    response = TestClient(app).get(
        "/market/company-news",
        params={
            "symbol": "600519.SH",
            "start_date": "2026-04-01",
            "end_date": "2026-04-18",
            "limit": 6,
        },
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "贵州茅台一季度营收保持增长"
    assert response.json()["items"][0]["source"] == "证券时报"


def test_market_insider_trades_returns_items(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_insider_trades_payload",
        lambda *_args, **_kwargs: {
            "symbol": "600519.SH",
            "start_date": "2026-04-01",
            "end_date": "2026-04-18",
            "limit": 6,
            "items": [
                {
                    "ticker": "600519.SH",
                    "issuer": "贵州茅台",
                    "name": "张三",
                    "title": "董事",
                    "is_board_director": True,
                    "transaction_date": "2026-04-10",
                    "transaction_shares": 1000.0,
                    "transaction_price_per_share": 1680.0,
                    "transaction_value": 1680000.0,
                    "shares_owned_before_transaction": 50000.0,
                    "shares_owned_after_transaction": 51000.0,
                    "security_title": "A股",
                    "filing_date": "2026-04-12",
                }
            ],
        },
    )

    response = TestClient(app).get(
        "/market/insider-trades",
        params={
            "symbol": "600519.SH",
            "start_date": "2026-04-01",
            "end_date": "2026-04-18",
            "limit": 6,
        },
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["issuer"] == "贵州茅台"
    assert response.json()["items"][0]["transaction_value"] == 1680000.0


def test_market_financial_metrics_returns_502_when_provider_errors(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_financial_metrics_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("metrics unavailable")),
    )

    response = TestClient(app, raise_server_exceptions=False).get(
        "/market/financial-metrics",
        params={"symbol": "600519.SH", "end_date": "2026-04-18"},
    )

    assert response.status_code == 502
    assert "metrics unavailable" in response.json()["detail"]
