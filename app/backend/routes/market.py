from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.backend.models.schemas import (
    KlineResponse,
    MarketCompanyNewsItem,
    MarketCompanyNewsResponse,
    MarketFinancialMetricItem,
    MarketFinancialMetricsResponse,
    MarketInsiderTradeItem,
    MarketInsiderTradesResponse,
    MarketSearchItem,
    MarketSearchResponse,
    RealtimeQuoteItem,
    RealtimeQuotesResponse,
)
from src.market_data.interface import (
    get_company_news_for_symbol,
    get_financial_metrics_for_symbol,
    get_insider_trades_for_symbol,
    get_realtime_quotes,
    search_securities,
)
from src.market_data.kline_service import build_kline_payload

router = APIRouter(prefix="/market")
logger = logging.getLogger(__name__)


def _raise_market_provider_error(operation: str, exc: Exception) -> None:
    logger.exception("Market provider failed during %s", operation, exc_info=exc)
    detail = str(exc) if str(exc) else f"{operation} provider unavailable"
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


def get_financial_metrics_payload(
    symbol: str,
    end_date: str,
    period: str = "ttm",
    limit: int = 10,
) -> dict:
    items = [
        MarketFinancialMetricItem(**metric.model_dump()).model_dump()
        for metric in get_financial_metrics_for_symbol(symbol, end_date, period=period, limit=limit)
    ]
    resolved_period = items[0]["period"] if items else period
    return {
        "symbol": symbol,
        "end_date": end_date,
        "period": resolved_period,
        "limit": limit,
        "items": items,
    }


def get_company_news_payload(
    symbol: str,
    end_date: str,
    start_date: str | None = None,
    limit: int = 1000,
) -> dict:
    items = [
        MarketCompanyNewsItem(**news.model_dump()).model_dump()
        for news in get_company_news_for_symbol(symbol, end_date, start_date=start_date, limit=limit)
    ]
    return {
        "symbol": symbol,
        "start_date": start_date,
        "end_date": end_date,
        "limit": limit,
        "items": items,
    }


def get_insider_trades_payload(
    symbol: str,
    end_date: str,
    start_date: str | None = None,
    limit: int = 1000,
) -> dict:
    items = [
        MarketInsiderTradeItem(**trade.model_dump()).model_dump()
        for trade in get_insider_trades_for_symbol(symbol, end_date, start_date=start_date, limit=limit)
    ]
    return {
        "symbol": symbol,
        "start_date": start_date,
        "end_date": end_date,
        "limit": limit,
        "items": items,
    }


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


@router.get("/quotes", response_model=RealtimeQuotesResponse)
async def quotes(symbols: str):
    symbol_list = [item.strip() for item in symbols.split(",") if item.strip()]
    try:
        return await run_in_threadpool(get_realtime_quotes_payload, symbol_list)
    except Exception as exc:
        _raise_market_provider_error("Realtime quotes", exc)


@router.get("/financial-metrics", response_model=MarketFinancialMetricsResponse)
async def financial_metrics(symbol: str, end_date: str, period: str = "ttm", limit: int = 10):
    try:
        return await run_in_threadpool(get_financial_metrics_payload, symbol, end_date, period, limit)
    except Exception as exc:
        _raise_market_provider_error("Financial metrics", exc)


@router.get("/company-news", response_model=MarketCompanyNewsResponse)
async def company_news(symbol: str, end_date: str, start_date: str | None = None, limit: int = 1000):
    try:
        return await run_in_threadpool(get_company_news_payload, symbol, end_date, start_date, limit)
    except Exception as exc:
        _raise_market_provider_error("Company news", exc)


@router.get("/insider-trades", response_model=MarketInsiderTradesResponse)
async def insider_trades(symbol: str, end_date: str, start_date: str | None = None, limit: int = 1000):
    try:
        return await run_in_threadpool(get_insider_trades_payload, symbol, end_date, start_date, limit)
    except Exception as exc:
        _raise_market_provider_error("Insider trades", exc)
