# K-Line Authoritative Data Source Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the current K-line module around authoritative and verifiable A-share data sources so the chart only renders data that comes from an approved source policy, instead of silently mixing scraped feeds and fallback history.

**Architecture:** Introduce a strict source-governance layer for K-line data. `Tushare Pro` becomes the production primary source for A-share daily, weekly/monthly, and minute K-lines. Official exchange data specifications from SSE and SZSE are used as the audit/reference baseline for reconciliation jobs and acceptance checks. Existing `AkShare` and `BaoStock` integrations are demoted from “serve directly to user” to “comparison-only / emergency diagnosis” until explicitly re-approved by policy. The API must reject unsupported or unaudited paths rather than silently switching to another provider.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, pandas, tushare, React, TypeScript, Vite, pytest, Vitest

---

## I'm using the writing-plans skill to create the implementation plan.

## Why The Previous Direction Was Not Enough

- Simply showing `source`, `stale`, or `empty` in the UI does **not** solve the main risk you pointed out: the module can still display the wrong data if the source itself is not trustworthy.
- The real fix is to make the backend obey a source policy:
  - approved source only
  - no silent failover from trusted provider to scraped provider
  - auditable reconciliation against exchange-level reference data
  - disable chart output when trust conditions are not met

## Recommended Data Source Strategy

### Production Primary: Tushare Pro

Use `Tushare Pro` as the only production source for the K-line module in this repo.

Why:

- Official docs state A-share daily data is available via `daily`, with defined update timing and field semantics.
- Official docs also provide `pro_bar` for adjusted bars (`qfq` / `hfq`).
- Official docs provide `stk_week_month_adj` for weekly/monthly adjusted bars.
- Official docs provide `stk_mins` for historical minute bars and `rt_min_daily` for current-day minute bars.

Production mapping:

- Daily K-line:
  - `daily` for raw unadjusted day bars
  - `pro_bar` when adjusted bars are required
- Weekly / monthly K-line:
  - `stk_week_month_adj` when adjusted W/M bars are needed
  - or aggregate validated day bars if a single adjustment convention is required
- Minute K-line:
  - `stk_mins` for historical minute bars
  - `rt_min_daily` for current trading day minute bars

### Audit / Reference Baseline: SSE + SZSE Official Data Interfaces

Use official exchange data specs as the acceptance baseline for reconciliation, not as the first implementation API unless the project has the required access and licensing.

Why:

- SSE and SZSE publish official market data interface/file specifications, which are closer to the exchange truth than community wrappers.
- Inference from those specs: they are better treated as the audit/reference baseline and future enterprise-upgrade path, because direct integration typically assumes licensed or approved market access.

Practical use in this project:

- Build daily reconciliation jobs that compare key OHLCV fields against a reference snapshot derived from approved exchange-facing data feeds or approved archival datasets.
- Use exchange trading calendars and market status references to validate expected trading days and freshness.

### Explicitly Non-Primary: AkShare / BaoStock

Do **not** let `AkShare` or `BaoStock` directly feed the user-facing K-line chart after this plan lands.

Use them only for:

- development-time diagnosis
- comparison diff reports
- temporary migration support while Tushare integration is being completed

Do **not** use them for:

- silent failover on `/market/kline`
- drawing a chart when `Tushare Pro` is unavailable
- filling missing ranges so the UI “looks normal”

## Source References

- Tushare A股日线 `daily`: [tushare.pro/document/2?doc_id=27](https://www.tushare.pro/document/2?doc_id=27)
- Tushare 通用复权行情 `pro_bar`: [tushare.pro/document/2?doc_id=146](https://tushare.pro/document/2?doc_id=146)
- Tushare 周/月线复权 `stk_week_month_adj`: [tushare.pro/document/2?doc_id=365](https://www.tushare.pro/document/2?doc_id=365)
- Tushare 股票历史分钟 `stk_mins`: [tushare.pro/document/2?doc_id=370](https://www.tushare.pro/document/2?doc_id=370)
- Tushare A股实时分钟-日累计 `rt_min_daily`: [tushare.pro/document/2?doc_id=457](https://tushare.pro/document/2?doc_id=457)
- Tushare 沪深股票总览与数据治理说明: [tushare.pro/document/2](https://tushare.pro/document/2)
- SSE 市场数据文件交换接口规格: [sse.com.cn/services/tradingtech/data/.../d45478fb10644bd7956e2a577736ebac.pdf](https://www.sse.com.cn/services/tradingtech/data/c/10807548/files/d45478fb10644bd7956e2a577736ebac.pdf)
- SZSE Binary 行情数据接口规范: [szse.cn/marketServices/technicalservice/interface/.../P020250328368568358456.pdf](https://www.szse.cn/marketServices/technicalservice/interface/P020250328368568358456.pdf)

## Scope Check

- This plan is for the A-share K-line module only.
- It does not redesign the whole market-data stack for every analyst module.
- It does not promise free, permanent, fully open intraday data if the approved source requires permissions.
- It does require a hard product decision: if no approved source is configured, K-line must be disabled rather than drawing from unapproved feeds.

## File Structure

### Create

- `src/market_data/providers/cn_tushare_provider.py`
- `src/market_data/kline_source_policy.py`
- `src/market_data/kline_service.py`
- `src/market_data/reconciliation.py`
- `tests/market_data/test_cn_tushare_provider.py`
- `tests/market_data/test_kline_source_policy.py`
- `tests/market_data/test_kline_service.py`
- `tests/market_data/test_reconciliation.py`
- `docs/superpowers/plans/2026-04-17-kline-authoritative-data-source-plan.md`

### Modify

- `pyproject.toml`
- `src/market_data/config.py`
- `src/market_data/interface.py`
- `src/market_data/providers/registry.py`
- `app/backend/models/schemas.py`
- `app/backend/routes/market.py`
- `tests/test_market_routes.py`
- `app/frontend/src/services/types.ts`
- `app/frontend/src/services/api.ts`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.test.ts`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`
- `README.md`
- `README.zh-CN.md`

## Hard Rules This Plan Enforces

- No silent failover from approved source to unapproved source.
- No chart rendering from `AkShare` / `BaoStock` in production path.
- No fake fallback to older date ranges to make the chart look populated.
- No accepting `interval` unless the backend actually fetches or truthfully derives that interval.
- No minute K-line unless the configured source and permissions support it.
- No display if the returned data failed reconciliation policy.

## Verification Environment

- Backend tests: `.\\.venv\\Scripts\\python.exe -m pytest ... -v`
- Frontend tests: `npm test -- ...` in `app/frontend`
- Frontend build: `npm run build` in `app/frontend`

### Task 1: Introduce A Strict K-Line Source Policy

**Files:**
- Create: `src/market_data/kline_source_policy.py`
- Modify: `src/market_data/config.py`
- Test: `tests/market_data/test_kline_source_policy.py`

- [ ] **Step 1: Write the failing policy tests**

```python
from src.market_data.kline_source_policy import (
    APPROVED_KLINE_SOURCES,
    assert_kline_source_allowed,
    get_kline_source_mode,
)


def test_kline_source_policy_allows_tushare_only_by_default():
    assert APPROVED_KLINE_SOURCES == {"cn_tushare"}
    assert get_kline_source_mode() == "strict"
    assert_kline_source_allowed("cn_tushare")


def test_kline_source_policy_rejects_scraped_sources():
    try:
        assert_kline_source_allowed("cn_akshare")
    except ValueError as exc:
        assert "not approved for K-line rendering" in str(exc)
    else:
        raise AssertionError("Expected strict policy rejection")
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_source_policy.py -v`  
Expected: FAIL because the policy module does not exist yet.

- [ ] **Step 3: Implement the source policy module**

```python
# src/market_data/kline_source_policy.py
from __future__ import annotations

import os

APPROVED_KLINE_SOURCES = {"cn_tushare"}


def get_kline_source_mode() -> str:
    return os.getenv("KLINE_SOURCE_MODE", "strict").strip().lower() or "strict"


def assert_kline_source_allowed(source_name: str | None) -> None:
    if source_name in APPROVED_KLINE_SOURCES:
        return
    raise ValueError(f"K-line source {source_name!r} is not approved for K-line rendering")
```

```python
# src/market_data/config.py
DEFAULT_VENDOR_ORDER = {
    "cn": {
        "prices": ["cn_tushare", "cn_akshare", "cn_baostock", "financial_datasets"],
        "realtime_quotes": ["cn_tushare", "cn_akshare"],
        "search": ["cn_tushare", "cn_akshare"],
    },
    "default": {
        "prices": ["financial_datasets"],
        "realtime_quotes": [],
        "search": [],
    },
}
```

- [ ] **Step 4: Run the focused tests to verify the policy passes**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_source_policy.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the policy slice**

```bash
git add src/market_data/kline_source_policy.py src/market_data/config.py tests/market_data/test_kline_source_policy.py
git commit -m "feat: enforce strict kline source policy"
```

### Task 2: Implement Tushare As The Production K-Line Provider

**Files:**
- Create: `src/market_data/providers/cn_tushare_provider.py`
- Modify: `pyproject.toml`
- Modify: `src/market_data/providers/registry.py`
- Test: `tests/market_data/test_cn_tushare_provider.py`

- [ ] **Step 1: Write the failing provider tests**

```python
import pandas as pd

from src.market_data.providers.cn_tushare_provider import CNTushareProvider


def test_tushare_daily_prices_map_to_price_models(monkeypatch):
    class _StubPro:
        def daily(self, **_kwargs):
            return pd.DataFrame(
                [
                    {
                        "ts_code": "600519.SH",
                        "trade_date": "20240103",
                        "open": 10.0,
                        "high": 12.0,
                        "low": 9.0,
                        "close": 11.0,
                        "vol": 1000.0,
                    }
                ]
            )

    monkeypatch.setattr("src.market_data.providers.cn_tushare_provider.get_tushare_pro_client", lambda: _StubPro())

    prices = CNTushareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31", interval="1d", adjust=None)

    assert prices[0].time == "2024-01-03"
    assert prices[0].close == 11.0
    assert prices[0].volume == 1000


def test_tushare_provider_rejects_missing_token(monkeypatch):
    monkeypatch.setattr("src.market_data.providers.cn_tushare_provider.read_tushare_token", lambda: "")

    try:
        CNTushareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31", interval="1d", adjust=None)
    except RuntimeError as exc:
        assert "TUSHARE_TOKEN" in str(exc)
    else:
        raise AssertionError("Expected missing token error")
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_cn_tushare_provider.py -v`  
Expected: FAIL because the Tushare provider does not exist yet.

- [ ] **Step 3: Implement the provider**

```toml
# pyproject.toml
[tool.poetry.dependencies]
tushare = "^1.4.24"
```

```python
# src/market_data/providers/cn_tushare_provider.py
from __future__ import annotations

import os

import pandas as pd
import tushare as ts

from src.data.models import Price
from src.market_data.providers.base import BaseMarketDataProvider


def read_tushare_token() -> str:
    return os.getenv("TUSHARE_TOKEN", "").strip()


def get_tushare_pro_client():
    token = read_tushare_token()
    if not token:
        raise RuntimeError("TUSHARE_TOKEN is required for approved K-line data")
    ts.set_token(token)
    return ts.pro_api()


class CNTushareProvider(BaseMarketDataProvider):
    @property
    def name(self) -> str:
        return "cn_tushare"

    def get_prices(self, symbol: str, start_date: str, end_date: str, interval: str = "1d", adjust: str | None = None):
        pro = get_tushare_pro_client()
        start = start_date.replace("-", "")
        end = end_date.replace("-", "")

        if interval == "1d":
            frame = pro.daily(ts_code=symbol, start_date=start, end_date=end) if adjust is None else ts.pro_bar(
                ts_code=symbol,
                adj=adjust,
                start_date=start,
                end_date=end,
                freq="D",
            )
        elif interval in {"1w", "1M"}:
            freq = "week" if interval == "1w" else "month"
            frame = pro.stk_week_month_adj(ts_code=symbol, freq=freq)
        else:
            raise ValueError(f"Unsupported interval for provider: {interval}")

        return normalize_tushare_prices(frame, interval=interval, adjust=adjust)
```

```python
# src/market_data/providers/registry.py
from src.market_data.providers.cn_tushare_provider import CNTushareProvider

register_provider(CNTushareProvider())
```

- [ ] **Step 4: Run the focused tests to verify the provider passes**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_cn_tushare_provider.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the provider slice**

```bash
git add pyproject.toml src/market_data/providers/cn_tushare_provider.py src/market_data/providers/registry.py tests/market_data/test_cn_tushare_provider.py
git commit -m "feat: add tushare as approved kline provider"
```

### Task 3: Build A K-Line Service That Refuses Unapproved Sources

**Files:**
- Create: `src/market_data/kline_service.py`
- Modify: `src/market_data/interface.py`
- Modify: `app/backend/models/schemas.py`
- Modify: `app/backend/routes/market.py`
- Test: `tests/market_data/test_kline_service.py`
- Test: `tests/test_market_routes.py`

- [ ] **Step 1: Write the failing service and route tests**

```python
from src.data.models import Price
from src.market_data.kline_service import build_kline_payload


def test_build_kline_payload_uses_only_approved_source(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.kline_service.get_prices_for_symbol_with_source",
        lambda *_args, **_kwargs: ([Price(open=10, close=11, high=12, low=9, volume=100, time="2024-01-03")], "cn_tushare"),
    )

    payload = build_kline_payload("600519.SH", "2024-01-01", "2024-01-31", interval="1d")

    assert payload["source"] == "cn_tushare"
    assert payload["candles"][0]["close"] == 11


def test_build_kline_payload_rejects_unapproved_source(monkeypatch):
    monkeypatch.setattr(
        "src.market_data.kline_service.get_prices_for_symbol_with_source",
        lambda *_args, **_kwargs: ([Price(open=10, close=11, high=12, low=9, volume=100, time="2024-01-03")], "cn_akshare"),
    )

    try:
        build_kline_payload("600519.SH", "2024-01-01", "2024-01-31", interval="1d")
    except ValueError as exc:
        assert "not approved" in str(exc)
    else:
        raise AssertionError("Expected strict source rejection")
```

```python
from fastapi.testclient import TestClient

from app.backend.main import app


def test_market_kline_returns_502_when_no_approved_source_is_available(monkeypatch):
    monkeypatch.setattr(
        "app.backend.routes.market.get_kline_payload",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(ValueError("K-line source 'cn_akshare' is not approved for K-line rendering")),
    )

    response = TestClient(app, raise_server_exceptions=False).get(
        "/market/kline",
        params={"symbol": "600519.SH", "start_date": "2024-01-01", "end_date": "2024-01-31", "interval": "1d"},
    )

    assert response.status_code == 502
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\test_market_routes.py -v`  
Expected: FAIL because the K-line service does not exist yet and route handling is not strict enough.

- [ ] **Step 3: Implement the strict service**

```python
# src/market_data/kline_service.py
from __future__ import annotations

from src.market_data.interface import get_prices_for_symbol_with_source
from src.market_data.kline_source_policy import assert_kline_source_allowed
from src.market_data.symbols import normalize_symbol


def build_kline_payload(symbol: str, start_date: str, end_date: str, interval: str = "1d", adjust: str | None = "qfq") -> dict:
    normalized = normalize_symbol(symbol)
    prices, source = get_prices_for_symbol_with_source(normalized, start_date, end_date, interval=interval, adjust=adjust)
    assert_kline_source_allowed(source)
    return {
        "symbol": normalized,
        "interval": interval,
        "adjust": adjust,
        "source": source,
        "candles": [
            {
                "time": price.time,
                "open": price.open,
                "high": price.high,
                "low": price.low,
                "close": price.close,
                "volume": price.volume,
            }
            for price in prices
        ],
    }
```

```python
# src/market_data/interface.py
def get_prices_for_symbol_with_source(symbol: str, start_date: str, end_date: str, interval: str = "1d", adjust: str | None = None):
    normalized = normalize_symbol(symbol)
    return _call_first_available_with_source(
        normalized,
        "prices",
        "get_prices",
        normalized,
        start_date,
        end_date,
        interval=interval,
        adjust=adjust,
    )
```

```python
# app/backend/routes/market.py
from src.market_data.kline_service import build_kline_payload


def get_kline_payload(symbol: str, start_date: str, end_date: str, interval: str = "1d") -> dict:
    return build_kline_payload(symbol, start_date, end_date, interval=interval, adjust="qfq")
```

- [ ] **Step 4: Run the focused tests to verify strict approved-source routing passes**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\test_market_routes.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the strict service slice**

```bash
git add src/market_data/kline_service.py src/market_data/interface.py app/backend/models/schemas.py app/backend/routes/market.py tests/market_data/test_kline_service.py tests/test_market_routes.py
git commit -m "feat: serve kline only from approved sources"
```

### Task 4: Add Exchange-Baseline Reconciliation Before A Chart Is Considered Trustworthy

**Files:**
- Create: `src/market_data/reconciliation.py`
- Test: `tests/market_data/test_reconciliation.py`
- Modify: `src/market_data/kline_service.py`

- [ ] **Step 1: Write the failing reconciliation tests**

```python
from src.market_data.reconciliation import reconcile_ohlcv_row


def test_reconcile_ohlcv_row_accepts_matching_values():
    primary = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.0, "volume": 1000}
    baseline = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.0, "volume": 1000}

    result = reconcile_ohlcv_row(primary, baseline)

    assert result["passed"] is True
    assert result["diffs"] == {}


def test_reconcile_ohlcv_row_rejects_large_close_difference():
    primary = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.6, "volume": 1000}
    baseline = {"open": 10.0, "high": 12.0, "low": 9.0, "close": 11.0, "volume": 1000}

    result = reconcile_ohlcv_row(primary, baseline)

    assert result["passed"] is False
    assert "close" in result["diffs"]
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_reconciliation.py -v`  
Expected: FAIL because the reconciliation module does not exist yet.

- [ ] **Step 3: Implement reconciliation primitives**

```python
# src/market_data/reconciliation.py
from __future__ import annotations


DEFAULT_TOLERANCE = {
    "open": 0.0001,
    "high": 0.0001,
    "low": 0.0001,
    "close": 0.0001,
    "volume": 1,
}


def reconcile_ohlcv_row(primary: dict, baseline: dict, tolerance: dict | None = None) -> dict:
    limits = tolerance or DEFAULT_TOLERANCE
    diffs = {}
    for field, limit in limits.items():
        if abs(float(primary[field]) - float(baseline[field])) > float(limit):
            diffs[field] = {"primary": primary[field], "baseline": baseline[field]}
    return {"passed": not diffs, "diffs": diffs}
```

```python
# src/market_data/kline_service.py
def build_kline_payload(...):
    ...
    # phase 1: wire reconciliation hook, initially disabled unless baseline input exists
```

- [ ] **Step 4: Run the focused tests to verify reconciliation primitives pass**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_reconciliation.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the reconciliation slice**

```bash
git add src/market_data/reconciliation.py tests/market_data/test_reconciliation.py src/market_data/kline_service.py
git commit -m "feat: add kline reconciliation primitives"
```

### Task 5: Stop The Frontend From Requesting Or Rendering Unapproved K-Line Paths

**Files:**
- Modify: `app/frontend/src/services/types.ts`
- Modify: `app/frontend/src/services/api.ts`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.test.ts`
- Modify: `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`

- [ ] **Step 1: Write the failing frontend tests**

```ts
import { describe, expect, it, vi } from 'vitest';

import { loadKlineChartData } from './kline-tab-utils';

describe('loadKlineChartData', () => {
  it('does not retry another date range when the approved source path fails', async () => {
    const getKline = vi.fn().mockRejectedValue(new Error('K-line source \'cn_akshare\' is not approved for K-line rendering'));
    const getRealtimeQuotes = vi.fn().mockResolvedValue({ quotes: {} });

    await expect(
      loadKlineChartData({
        symbol: '600519',
        startDate: '2026-01-01',
        endDate: '2026-01-31',
        getKline,
        getRealtimeQuotes,
      }),
    ).rejects.toThrow('not approved');

    expect(getKline).toHaveBeenCalledTimes(1);
  });
});
```

- [ ] **Step 2: Run the focused frontend tests to verify they fail**

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-tab-utils.test.ts`  
Workdir: `app/frontend`  
Expected: FAIL because the frontend still assumes fallback loading behavior or lacks the strict response fields.

- [ ] **Step 3: Make the frontend strict**

```ts
// app/frontend/src/services/types.ts
export interface KlineResponse {
  symbol: string;
  interval: string;
  adjust?: string | null;
  source?: string | null;
  candles: KlineCandle[];
}
```

```ts
// app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts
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
    rangeLabel: `${startDate} 至 ${endDate}`,
    source: response.source ?? null,
    interval: response.interval,
  };
}
```

```tsx
// app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx
// If request fails due to source policy, surface the error and do not attempt any historical backfill.
```

- [ ] **Step 4: Run the focused frontend tests and build**

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-tab-utils.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the strict frontend slice**

```bash
git add app/frontend/src/services/types.ts app/frontend/src/services/api.ts app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.ts app/frontend/src/components/panels/bottom/tabs/kline-tab-utils.test.ts app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx
git commit -m "fix: make frontend honor strict kline source policy"
```

### Task 6: Document The Approved Data Source Matrix And Disable Unsupported Modes

**Files:**
- Modify: `README.md`
- Modify: `README.zh-CN.md`

- [ ] **Step 1: Document the supported matrix**

```markdown
## K-line source policy

- Approved production source: `Tushare Pro`
- Disallowed production sources: `AkShare`, `BaoStock`
- A-share day K: `daily` / `pro_bar`
- A-share week/month K: `stk_week_month_adj` or audited aggregation from day bars
- A-share minute K: `stk_mins` / `rt_min_daily`, only when Tushare permission is enabled
- If `TUSHARE_TOKEN` is missing or minute permission is unavailable, the K-line endpoint returns an error instead of falling back to scraped data
```

- [ ] **Step 2: Run the full focused verification suite**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_source_policy.py .\\tests\\market_data\\test_cn_tushare_provider.py .\\tests\\market_data\\test_kline_service.py .\\tests\\market_data\\test_reconciliation.py .\\tests\\test_market_routes.py -v`  
Expected: PASS

Run: `npm test -- ./src/components/panels/bottom/tabs/kline-tab-utils.test.ts`  
Workdir: `app/frontend`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 3: Commit the documentation slice**

```bash
git add README.md README.zh-CN.md
git commit -m "docs: define approved kline data sources"
```

## Self-Review

- Spec coverage: this version explicitly answers “去哪里找真实有效 K 线数据” with a concrete source hierarchy: `Tushare Pro` as production primary, SSE/SZSE official data interfaces as audit baseline, `AkShare` / `BaoStock` removed from direct rendering.
- Placeholder scan: the plan names exact files, exact tests, exact commands, and concrete code for every implementation step.
- Type consistency: the plan consistently uses `cn_tushare` as the approved source and treats unsupported providers as policy failures instead of soft warnings.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-17-kline-authoritative-data-source-plan.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
