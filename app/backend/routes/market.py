from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.backend.models.schemas import (
    KlineResponse,
    MarketSearchItem,
    MarketSearchResponse,
    RealtimeQuoteItem,
    RealtimeQuotesResponse,
)
from src.market_data.interface import get_realtime_quotes, search_securities
from src.market_data.kline_service import build_kline_payload

router = APIRouter(prefix="/market")
logger = logging.getLogger(__name__)


def _raise_market_provider_error(operation: str, exc: Exception) -> None:
    logger.exception("Market provider failed during %s", operation, exc_info=exc)
    detail = str(exc) if operation == "K-line data" and str(exc) else f"{operation} provider unavailable"
    raise HTTPException(status_code=502, detail=detail) from exc


def get_stock_search_payload(query: str) -> dict:
    items = [MarketSearchItem(**item).model_dump() for item in search_securities(query)]
    return {"items": items}


def get_kline_payload(symbol: str, start_date: str, end_date: str, interval: str = "1d") -> dict:
    adjust = None if interval.endswith("m") else "qfq"
    return build_kline_payload(symbol, start_date, end_date, interval=interval, adjust=adjust)


def get_realtime_quotes_payload(symbols: list[str]) -> dict:
    raw_quotes = get_realtime_quotes(symbols)
    quotes = {
        symbol: RealtimeQuoteItem(**({"symbol": symbol} | payload)).model_dump()
        for symbol, payload in raw_quotes.items()
    }
    return {"quotes": quotes}


@router.get("/stock-search", response_model=MarketSearchResponse)
async def stock_search(query: str):
    try:
        return await run_in_threadpool(get_stock_search_payload, query)
    except Exception as exc:
        _raise_market_provider_error("Stock search", exc)


@router.get("/kline", response_model=KlineResponse)
async def market_kline(symbol: str, start_date: str, end_date: str, interval: str = "1d"):
    try:
        return await run_in_threadpool(get_kline_payload, symbol, start_date, end_date, interval)
    except Exception as exc:
        _raise_market_provider_error("K-line data", exc)


@router.get("/realtime-quotes", response_model=RealtimeQuotesResponse)
async def realtime_quotes(symbols: str):
    symbol_list = [item.strip() for item in symbols.split(",") if item.strip()]
    try:
        return await run_in_threadpool(get_realtime_quotes_payload, symbol_list)
    except Exception as exc:
        _raise_market_provider_error("Realtime quotes", exc)
