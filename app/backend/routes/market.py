from __future__ import annotations

from fastapi import APIRouter

from app.backend.models.schemas import (
    KlineCandle,
    KlineResponse,
    MarketSearchItem,
    MarketSearchResponse,
    RealtimeQuoteItem,
    RealtimeQuotesResponse,
)
from src.market_data.interface import (
    get_prices_for_symbol,
    get_realtime_quotes,
    search_securities,
)
from src.market_data.symbols import normalize_symbol

router = APIRouter(prefix="/market")


def get_stock_search_payload(query: str) -> dict:
    items = [MarketSearchItem(**item).model_dump() for item in search_securities(query)]
    return {"items": items}


def get_kline_payload(symbol: str, start_date: str, end_date: str, interval: str = "1d") -> dict:
    prices = get_prices_for_symbol(symbol, start_date, end_date)
    candles = [
        KlineCandle(
            time=price.time,
            open=price.open,
            high=price.high,
            low=price.low,
            close=price.close,
            volume=price.volume,
        ).model_dump()
        for price in prices
    ]
    return {"symbol": normalize_symbol(symbol), "interval": interval, "candles": candles}


def get_realtime_quotes_payload(symbols: list[str]) -> dict:
    raw_quotes = get_realtime_quotes(symbols)
    quotes = {
        symbol: RealtimeQuoteItem(symbol=symbol, **payload).model_dump()
        for symbol, payload in raw_quotes.items()
    }
    return {"quotes": quotes}


@router.get("/stock-search", response_model=MarketSearchResponse)
async def stock_search(query: str):
    return get_stock_search_payload(query)


@router.get("/kline", response_model=KlineResponse)
async def market_kline(symbol: str, start_date: str, end_date: str, interval: str = "1d"):
    return get_kline_payload(symbol, start_date, end_date, interval=interval)


@router.get("/realtime-quotes", response_model=RealtimeQuotesResponse)
async def realtime_quotes(symbols: str):
    symbol_list = [item.strip() for item in symbols.split(",") if item.strip()]
    return get_realtime_quotes_payload(symbol_list)
