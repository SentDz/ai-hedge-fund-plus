# K-Line Module Real Data Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the current decorative K-line workflow with a truthful, production-credible market chart module that only renders real candles for the exact requested window, exposes where the data came from, and fails visibly instead of fabricating a plausible-looking chart.

**Architecture:** Move K-line truth into a dedicated backend service that owns provider selection, interval validation, aggregation, freshness checks, and response metadata. The FastAPI route becomes a thin adapter over that service. The frontend stops inventing fallback history, renders only the returned candles, and surfaces provenance, staleness, and empty/error states directly in the panel so users can tell whether the chart is trustworthy.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, pandas, AkShare, BaoStock, React, TypeScript, Vite, lightweight-charts, pytest, Vitest

---

## I'm using the writing-plans skill to create the implementation plan.

## Scope Check

- This plan covers one subsystem: the current K-line module spanning `src/market_data/`, `app/backend/routes/market.py`, and the bottom-panel frontend tab.
- The goal is not “more charts”; the goal is truthfulness. A blank chart with an explicit reason is acceptable. A plausible chart from the wrong time range is not.
- This plan intentionally does **not** add fake intraday support. If a requested interval cannot be produced honestly from the available providers, the backend must reject it.

## Current Problems To Eliminate

- The backend accepts `interval` but does not actually use it when fetching history.
- The frontend helper silently backfills candles from prior years when the requested range is empty, which makes the chart look valid while showing the wrong time window.
- Historical candles and realtime quotes can come from different providers, but the UI does not tell the user that.
- The frontend previously derived dates with UTC slicing, which can shift the end date by one day in Asia/Shanghai.
- The UI has no first-class “data unavailable”, “provider degraded”, or “stale history” state. It mostly shows a chart or a generic error.

## File Structure

### Create

- `src/market_data/kline_service.py`
- `tests/market_data/test_kline_service.py`
- `app/frontend/src/components/panels/bottom/tabs/kline-metadata.tsx`
- `app/frontend/src/components/panels/bottom/tabs/kline-metadata.test.tsx`
- `docs/superpowers/plans/2026-04-17-kline-module-real-data-hardening.md`

### Modify

- `src/market_data/interface.py`
- `src/market_data/config.py`
- `src/market_data/providers/cn_akshare_provider.py`
- `src/market_data/providers/cn_baostock_provider.py`
- `app/backend/models/schemas.py`
- `app/backend/routes/market.py`
- `tests/market_data/test_interface.py`
- `tests/test_market_routes.py`
- `app/frontend/src/services/types.ts`
- `app/frontend/src/services/api.ts`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.test.ts`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`
- `app/frontend/src/components/panels/bottom/tabs/kline-date-utils.ts`
- `app/frontend/src/components/panels/bottom/tabs/kline-date-utils.test.ts`
- `README.md`
- `README.zh-CN.md`

## Verification Environment

- Backend tests: `.\\.venv\\Scripts\\python.exe -m pytest ... -v`
- Frontend tests: `npm test -- ...` in `app/frontend`
- Frontend build: `npm run build` in `app/frontend`

### Task 1: Freeze A Truthful K-Line Backend Contract

**Files:**
- Create: `src/market_data/kline_service.py`
- Modify: `app/backend/models/schemas.py`
- Modify: `app/backend/routes/market.py`
- Test: `tests/market_data/test_kline_service.py`
- Test: `tests/test_market_routes.py`

- [ ] **Step 1: Write the failing service and route tests**

```python
from src.data.models import Price
from src.market_data.kline_service import build_kline_payload


def test_build_kline_payload_returns_exact_requested_range_without_backfill(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.kline_service.get_prices_for_symbol_with_source",
        lambda *_args, **_kwargs: (
            [Price(open=10, close=11, high=12, low=9, volume=100, time="2024-01-03")],
            "cn_baostock",
        ),
    )
    monkeypatch.setattr(
        "src.market_data.kline_service.get_last_cn_trading_day",
        lambda *_args, **_kwargs: "2024-01-31",
    )

    payload = build_kline_payload("600519", "2024-01-01", "2024-01-31", "1d")

    assert payload["symbol"] == "600519.SH"
    assert payload["source"] == "cn_baostock"
    assert payload["requested_start_date"] == "2024-01-01"
    assert payload["requested_end_date"] == "2024-01-31"
    assert payload["returned_start_date"] == "2024-01-03"
    assert payload["returned_end_date"] == "2024-01-03"
    assert payload["data_status"] == "stale"
    assert payload["candles"][0]["close"] == 11
```

```python
from fastapi.testclient import TestClient

from app.backend.main import app


def test_market_kline_returns_metadata_for_truthful_rendering(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.build_kline_payload",
        lambda *_args, **_kwargs: {
            "symbol": "600519.SH",
            "interval": "1d",
            "source": "cn_baostock",
            "requested_start_date": "2024-01-01",
            "requested_end_date": "2024-01-31",
            "returned_start_date": "2024-01-03",
            "returned_end_date": "2024-01-03",
            "data_status": "stale",
            "message": "Latest candle is older than requested end date.",
            "candles": [
                {"time": "2024-01-03", "open": 10, "high": 12, "low": 9, "close": 11, "volume": 100}
            ],
        },
    )

    response = TestClient(app).get(
        "/market/kline",
        params={"symbol": "600519", "start_date": "2024-01-01", "end_date": "2024-01-31", "interval": "1d"},
    )

    assert response.status_code == 200
    assert response.json()["data_status"] == "stale"
    assert response.json()["source"] == "cn_baostock"
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\test_market_routes.py -v`  
Expected: FAIL with `ModuleNotFoundError` for `src.market_data.kline_service` and missing K-line metadata fields in the route response.

- [ ] **Step 3: Add a dedicated K-line service and typed response metadata**

```python
# src/market_data/kline_service.py
from __future__ import annotations

from src.market_data.interface import get_prices_for_symbol_with_source
from src.market_data.symbols import normalize_symbol
from src.market_data.trade_calendar import get_last_cn_trading_day

SUPPORTED_KLINE_INTERVALS = {"1d", "1w", "1M"}


def build_kline_payload(symbol: str, start_date: str, end_date: str, interval: str = "1d") -> dict:
    normalized = normalize_symbol(symbol)
    if interval not in SUPPORTED_KLINE_INTERVALS:
        raise ValueError(f"Unsupported K-line interval: {interval}")

    prices, source = get_prices_for_symbol_with_source(normalized, start_date, end_date)
    candles = aggregate_prices(prices, interval)
    returned_start = candles[0]["time"] if candles else None
    returned_end = candles[-1]["time"] if candles else None
    last_trading_day = get_last_cn_trading_day(end_date)

    if not candles:
        data_status = "empty"
        message = "No candles were returned for the requested range."
    elif returned_end and returned_end < last_trading_day:
        data_status = "stale"
        message = "Latest candle is older than requested end date."
    else:
        data_status = "ready"
        message = None

    return {
        "symbol": normalized,
        "interval": interval,
        "source": source,
        "requested_start_date": start_date,
        "requested_end_date": end_date,
        "returned_start_date": returned_start,
        "returned_end_date": returned_end,
        "data_status": data_status,
        "message": message,
        "candles": candles,
    }
```

```python
# app/backend/models/schemas.py
class KlineResponse(BaseModel):
    symbol: str
    interval: str = "1d"
    source: Optional[str] = None
    requested_start_date: str
    requested_end_date: str
    returned_start_date: Optional[str] = None
    returned_end_date: Optional[str] = None
    data_status: str
    message: Optional[str] = None
    candles: List[KlineCandle]
```

```python
# app/backend/routes/market.py
from src.market_data.kline_service import build_kline_payload


def get_kline_payload(symbol: str, start_date: str, end_date: str, interval: str = "1d") -> dict:
    return build_kline_payload(symbol, start_date, end_date, interval)
```

- [ ] **Step 4: Run the focused tests to verify the contract passes**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\test_market_routes.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the contract slice**

```bash
git add src/market_data/kline_service.py app/backend/models/schemas.py app/backend/routes/market.py tests/market_data/test_kline_service.py tests/test_market_routes.py
git commit -m "feat: add truthful kline response contract"
```

### Task 2: Make Interval Handling Real Instead Of Decorative

**Files:**
- Modify: `src/market_data/kline_service.py`
- Modify: `src/market_data/interface.py`
- Modify: `tests/market_data/test_kline_service.py`
- Modify: `tests/market_data/test_interface.py`

- [ ] **Step 1: Write failing tests for aggregation and interval validation**

```python
from src.data.models import Price
from src.market_data.kline_service import aggregate_prices, build_kline_payload


def test_aggregate_prices_builds_weekly_ohlcv_from_daily_prices():
    prices = [
        Price(open=10, close=11, high=12, low=9, volume=100, time="2024-01-02"),
        Price(open=11, close=13, high=14, low=10, volume=200, time="2024-01-03"),
        Price(open=13, close=12, high=15, low=11, volume=300, time="2024-01-05"),
    ]

    candles = aggregate_prices(prices, "1w")

    assert candles == [
        {"time": "2024-01-05", "open": 10.0, "high": 15.0, "low": 9.0, "close": 12.0, "volume": 600.0}
    ]


def test_build_kline_payload_rejects_unsupported_interval(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.kline_service.get_prices_for_symbol_with_source",
        lambda *_args, **_kwargs: ([], "cn_akshare"),
    )

    try:
        build_kline_payload("600519", "2024-01-01", "2024-01-31", "5m")
    except ValueError as exc:
        assert "Unsupported K-line interval" in str(exc)
    else:
        raise AssertionError("Expected ValueError for unsupported interval")
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\market_data\\test_interface.py -v`  
Expected: FAIL because aggregation and interval validation are not implemented yet.

- [ ] **Step 3: Implement truthful interval support by aggregating from daily history**

```python
# src/market_data/kline_service.py
import pandas as pd


def aggregate_prices(prices: list, interval: str) -> list[dict]:
    rows = [
        {
            "time": price.time,
            "open": float(price.open),
            "high": float(price.high),
            "low": float(price.low),
            "close": float(price.close),
            "volume": float(price.volume),
        }
        for price in prices
    ]
    if interval == "1d":
        return rows
    if not rows:
        return []

    frame = pd.DataFrame(rows)
    frame["time"] = pd.to_datetime(frame["time"])
    frame = frame.set_index("time")
    rule = "W-FRI" if interval == "1w" else "ME"
    grouped = frame.resample(rule).agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    ).dropna()
    return [
        {
            "time": idx.strftime("%Y-%m-%d"),
            "open": float(row.open),
            "high": float(row.high),
            "low": float(row.low),
            "close": float(row.close),
            "volume": float(row.volume),
        }
        for idx, row in grouped.iterrows()
    ]
```

```python
# src/market_data/interface.py
def get_prices_for_symbol_with_source(symbol: str, start_date: str, end_date: str):
    normalized = normalize_symbol(symbol)
    return _call_first_available_with_source(
        normalized,
        "prices",
        "get_prices",
        normalized,
        start_date,
        end_date,
    )
```

- [ ] **Step 4: Run the focused tests to verify interval support passes**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\market_data\\test_interface.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the interval slice**

```bash
git add src/market_data/kline_service.py src/market_data/interface.py tests/market_data/test_kline_service.py tests/market_data/test_interface.py
git commit -m "feat: make kline intervals truthful"
```

### Task 3: Remove Frontend Time Travel And Fake Historical Backfill

**Files:**
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.test.ts`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-date-utils.ts`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-date-utils.test.ts`
- Modify: `app/frontend/src/services/types.ts`

- [ ] **Step 1: Write failing tests that lock out fake fallback behavior**

```ts
import { describe, expect, it, vi } from 'vitest';

import { loadKlineChartData } from './kline-tab-utils';

describe('loadKlineChartData', () => {
  it('does not backfill from prior years when the requested range is empty', async () => {
    const getKline = vi.fn().mockResolvedValue({
      symbol: '600519.SH',
      interval: '1d',
      source: 'cn_baostock',
      requested_start_date: '2026-01-01',
      requested_end_date: '2026-01-31',
      returned_start_date: null,
      returned_end_date: null,
      data_status: 'empty',
      message: 'No candles were returned for the requested range.',
      candles: [],
    });
    const getRealtimeQuotes = vi.fn().mockResolvedValue({ quotes: {} });

    const result = await loadKlineChartData({
      symbol: '600519',
      startDate: '2026-01-01',
      endDate: '2026-01-31',
      getKline,
      getRealtimeQuotes,
    });

    expect(getKline).toHaveBeenCalledTimes(1);
    expect(result.candles).toEqual([]);
    expect(result.dataStatus).toBe('empty');
  });
});
```

```ts
import { describe, expect, it } from 'vitest';

import { formatLocalDate } from './kline-date-utils';

describe('formatLocalDate', () => {
  it('uses the local calendar day instead of UTC slicing', () => {
    const date = new Date(2026, 3, 17, 0, 30, 0);
    expect(formatLocalDate(date)).toBe('2026-04-17');
  });
});
```

- [ ] **Step 2: Run the focused frontend tests to verify they fail**

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-tab-utils.test.ts ./src/components/panels/bottom/tabs/kline-date-utils.test.ts`  
Workdir: `app/frontend`  
Expected: FAIL because the loader still retries older windows or the returned type does not contain truthful metadata.

- [ ] **Step 3: Remove cross-year fallback and carry K-line metadata through the frontend type layer**

```ts
// app/frontend/src/services/types.ts
export interface KlineResponse {
  symbol: string;
  interval: string;
  source?: string | null;
  requested_start_date: string;
  requested_end_date: string;
  returned_start_date?: string | null;
  returned_end_date?: string | null;
  data_status: 'ready' | 'stale' | 'empty';
  message?: string | null;
  candles: KlineCandle[];
}
```

```ts
// app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts
interface LoadKlineChartDataResult {
  candles: KlineCandle[];
  quote: RealtimeQuoteItem | null;
  rangeLabel: string;
  source: string | null;
  dataStatus: 'ready' | 'stale' | 'empty';
  message: string | null;
}

export async function loadKlineChartData(...) {
  const normalizedSymbol = validateCnSymbol(symbol);
  const response = await getKline(normalizedSymbol, startDate, endDate, interval);

  void Promise.resolve()
    .then(() => getRealtimeQuotes([normalizedSymbol]))
    .then((quoteResponse) => onQuote?.(quoteResponse.quotes[normalizedSymbol] ?? null))
    .catch((error) => {
      onQuote?.(null);
      onQuoteError?.(error);
    });

  return {
    candles: response.candles,
    quote: null,
    rangeLabel: `${response.requested_start_date} 至 ${response.requested_end_date}`,
    source: response.source ?? null,
    dataStatus: response.data_status,
    message: response.message ?? null,
  };
}
```

```ts
// app/frontend/src/components/panels/bottom/tabs/kline-date-utils.ts
export function formatLocalDate(date: Date) {
  const year = date.getFullYear();
  const month = `${date.getMonth() + 1}`.padStart(2, '0');
  const day = `${date.getDate()}`.padStart(2, '0');
  return `${year}-${month}-${day}`;
}
```

- [ ] **Step 4: Run the focused frontend tests to verify truthful range handling passes**

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-tab-utils.test.ts ./src/components/panels/bottom/tabs/kline-date-utils.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the no-fake-backfill slice**

```bash
git add app/frontend/src/services/types.ts app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.test.ts app/frontend/src/components/panels/bottom/tabs/kline-date-utils.ts app/frontend/src/components/panels/bottom/tabs/kline-date-utils.test.ts
git commit -m "fix: remove fake kline backfill behavior"
```

### Task 4: Show Users Whether The K-Line Is Trustworthy

**Files:**
- Create: `app/frontend/src/components/panels/bottom/tabs/kline-metadata.tsx`
- Create: `app/frontend/src/components/panels/bottom/tabs/kline-metadata.test.tsx`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`
- Modify: `app/frontend/src/services/api.ts`
- Modify: `app/frontend/src/services/types.ts`

- [ ] **Step 1: Write failing UI tests for provenance and empty/stale states**

```tsx
import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import { KlineMetadata } from './kline-metadata';

describe('KlineMetadata', () => {
  it('renders source, returned range, and data status', () => {
    render(
      <KlineMetadata
        symbol="600519.SH"
        source="cn_baostock"
        interval="1d"
        requestedRange="2024-01-01 至 2024-01-31"
        returnedRange="2024-01-03 至 2024-01-03"
        dataStatus="stale"
        message="Latest candle is older than requested end date."
      />,
    );

    expect(screen.getByText('cn_baostock')).toBeInTheDocument();
    expect(screen.getByText('stale')).toBeInTheDocument();
    expect(screen.getByText('Latest candle is older than requested end date.')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run the focused UI test to verify it fails**

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-metadata.test.tsx`  
Workdir: `app/frontend`  
Expected: FAIL because `KlineMetadata` does not exist yet.

- [ ] **Step 3: Add an explicit metadata panel and render empty/stale truth states in the tab**

```tsx
// app/frontend/src/components/panels/bottom/tabs/kline-metadata.tsx
export function KlineMetadata({
  symbol,
  source,
  interval,
  requestedRange,
  returnedRange,
  dataStatus,
  message,
}: {
  symbol: string;
  source: string | null;
  interval: string;
  requestedRange: string;
  returnedRange: string;
  dataStatus: 'ready' | 'stale' | 'empty';
  message: string | null;
}) {
  return (
    <div className="grid gap-2 text-sm">
      <div>Symbol: {symbol}</div>
      <div>Source: {source ?? 'unknown'}</div>
      <div>Interval: {interval}</div>
      <div>Requested: {requestedRange}</div>
      <div>Returned: {returnedRange}</div>
      <div>Status: {dataStatus}</div>
      {message ? <div>{message}</div> : null}
    </div>
  );
}
```

```tsx
// app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx
const [dataStatus, setDataStatus] = useState<'ready' | 'stale' | 'empty'>('empty');
const [source, setSource] = useState<string | null>(null);
const [message, setMessage] = useState<string | null>(null);

setSource(result.source);
setDataStatus(result.dataStatus);
setMessage(result.message);

{candles.length === 0 ? (
  <Card className="border-amber-500/40 bg-transparent">
    <CardContent className="pt-6 text-sm text-amber-400">
      {message ?? 'No candles were returned for the requested range.'}
    </CardContent>
  </Card>
) : (
  <div ref={chartContainerRef} className="h-full w-full" />
)}
```

- [ ] **Step 4: Run the focused UI test and production build**

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-metadata.test.tsx ./src/components/panels/bottom/tabs/kline-tab-utils.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the UI truth-state slice**

```bash
git add app/frontend/src/components/panels/bottom/tabs/kline-metadata.tsx app/frontend/src/components/panels/bottom/tabs/kline-metadata.test.tsx app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx app/frontend/src/services/api.ts app/frontend/src/services/types.ts
git commit -m "feat: surface truthful kline metadata in ui"
```

### Task 5: Harden Provider Behavior So Failures Are Visible And Actionable

**Files:**
- Modify: `src/market_data/interface.py`
- Modify: `src/market_data/providers/cn_akshare_provider.py`
- Modify: `src/market_data/providers/cn_baostock_provider.py`
- Modify: `tests/market_data/test_interface.py`
- Modify: `tests/market_data/test_cn_akshare_provider.py`
- Modify: `tests/test_market_routes.py`

- [ ] **Step 1: Write failing tests for provider transparency**

```python
from src.data.models import Price
from src.market_data import interface


class _FailingProvider:
    def get_prices(self, *_args, **_kwargs):
        raise RuntimeError("provider unavailable")


class _FallbackProvider:
    def get_prices(self, *_args, **_kwargs):
        return [Price(open=1, close=2, high=3, low=1, volume=10, time="2024-01-02")]


def test_get_prices_for_symbol_with_source_returns_actual_successful_provider(monkeypatch):
    monkeypatch.setattr(interface, "get_provider_chain", lambda *_args, **_kwargs: ["primary", "fallback"])
    monkeypatch.setattr(
        interface,
        "get_provider",
        lambda name: _FailingProvider() if name == "primary" else _FallbackProvider(),
    )

    prices, source = interface.get_prices_for_symbol_with_source("300750", "2024-01-01", "2024-01-31")

    assert len(prices) == 1
    assert source == "fallback"
```

```python
import pandas as pd

from src.market_data.providers.cn_akshare_provider import CNAkshareProvider


def test_akshare_price_frame_requires_expected_columns(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist",
        lambda **_: pd.DataFrame([{"Date": "2024-01-02", "Open": 10, "Close": 11}]),
    )

    try:
        CNAkshareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31")
    except ValueError as exc:
        assert "missing columns" in str(exc)
    else:
        raise AssertionError("Expected ValueError for malformed provider frame")
```

- [ ] **Step 2: Run the focused provider tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_interface.py .\\tests\\market_data\\test_cn_akshare_provider.py -v`  
Expected: FAIL because provider provenance and malformed-frame validation are not yet enforced in a single place.

- [ ] **Step 3: Tighten provider and interface behavior around observability**

```python
# src/market_data/interface.py
def _call_first_available_with_source(symbol: str, category: str, method_name: str, *args, **kwargs):
    for provider_name in get_provider_chain(symbol, category):
        provider = get_provider(provider_name)
        if provider is None:
            continue
        try:
            result = getattr(provider, method_name)(*args, **kwargs)
        except Exception as exc:
            logger.warning("Market data provider %s failed for %s/%s: %s", provider_name, category, symbol, exc)
            continue
        if result:
            return result, provider_name
    return [], None
```

```python
# src/market_data/providers/cn_akshare_provider.py
required_columns = ["time", "open", "close", "high", "low", "volume"]
missing_columns = [column for column in required_columns if column not in frame.columns]
if missing_columns:
    raise ValueError(f"AkShare price dataframe missing columns: {missing_columns}")
```

```python
# src/market_data/providers/cn_baostock_provider.py
if getattr(result, "error_code", "1") != "0":
    return []
```

- [ ] **Step 4: Run the focused provider tests to verify the hardening passes**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_interface.py .\\tests\\market_data\\test_cn_akshare_provider.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the provider-hardening slice**

```bash
git add src/market_data/interface.py src/market_data/providers/cn_akshare_provider.py src/market_data/providers/cn_baostock_provider.py tests/market_data/test_interface.py tests/market_data/test_cn_akshare_provider.py
git commit -m "fix: harden kline provider truthfulness"
```

### Task 6: Run End-To-End Verification And Document The Non-Negotiable Truth Rules

**Files:**
- Modify: `README.md`
- Modify: `README.zh-CN.md`

- [ ] **Step 1: Document the truth rules for the K-line module**

```markdown
## K-Line truth rules

- The UI only renders candles returned for the exact requested range.
- The backend exposes the actual provider used for historical data.
- Unsupported intervals are rejected instead of silently ignored.
- Empty ranges stay empty; the system does not backfill from older years to make the chart look populated.
- Stale data is labeled explicitly when the latest returned candle is older than the requested end date.
```

- [ ] **Step 2: Run the complete focused verification suite**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\market_data\\test_interface.py .\\tests\\market_data\\test_cn_akshare_provider.py .\\tests\\test_market_routes.py -v`  
Expected: PASS

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-tab-utils.test.ts ./src/components/panels/bottom/tabs/kline-date-utils.test.ts ./src/components/panels/bottom/tabs/kline-metadata.test.tsx`  
Workdir: `app/frontend`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 3: Commit docs and verification**

```bash
git add README.md README.zh-CN.md
git commit -m "docs: define truthful kline behavior"
```

## Self-Review

- Spec coverage: the plan addresses all known “摆设” behaviors directly: fake interval support, fake range backfill, invisible provider switching, timezone drift, and missing stale/empty states.
- Placeholder scan: there are no `TODO`, `TBD`, or “handle appropriately” instructions without code or verification detail.
- Type consistency: the same K-line response metadata keys are used throughout the plan: `source`, `requested_start_date`, `requested_end_date`, `returned_start_date`, `returned_end_date`, `data_status`, and `message`.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-17-kline-module-real-data-hardening.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
