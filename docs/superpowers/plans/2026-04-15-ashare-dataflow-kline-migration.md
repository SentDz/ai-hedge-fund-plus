# A-Share Dataflow And K-Line Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an A-share-capable market-data pipeline to this repository, keep the current `financialdatasets.ai` path for non-CN symbols, and expose backend/frontend K-line support for A-share symbols without copying TradingAgents-AShare's directory layout into this codebase.

**Architecture:** Create a new `src/market_data/` package that mirrors the reference project's ideas, not its folder tree: symbol normalization, provider registry, CN trade-calendar helpers, CN providers (`akshare` primary, `baostock` fallback), and a reusable collector. Keep `src/tools/api.py` as the compatibility facade so existing agents and backtests continue to call the same functions. Add a dedicated FastAPI `market` router and a React bottom-panel K-line tab that consume the same normalized backend contracts.

**Tech Stack:** Python 3.11+, FastAPI, LangGraph, pandas, numpy, AkShare, BaoStock, stockstats, React, TypeScript, Vite, lightweight-charts, pytest, Poetry or `uv`

---

## Scope Check

- `TradingAgents-AShare/` is a behavior reference only, not the implementation target.
- The implementation target is this repo's existing structure: `src/`, `app/backend/`, `app/frontend/`, and `tests/`.
- Prefer facade changes over touching every analyst module. If `src/tools/api.py` routes CN symbols correctly, do not duplicate routing logic inside each agent.

## File Structure

### Create

- `src/market_data/__init__.py`
- `src/market_data/config.py`
- `src/market_data/symbols.py`
- `src/market_data/trade_calendar.py`
- `src/market_data/interface.py`
- `src/market_data/collector.py`
- `src/market_data/providers/__init__.py`
- `src/market_data/providers/base.py`
- `src/market_data/providers/registry.py`
- `src/market_data/providers/financial_datasets_provider.py`
- `src/market_data/providers/cn_akshare_provider.py`
- `src/market_data/providers/cn_baostock_provider.py`
- `app/backend/routes/market.py`
- `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`
- `tests/market_data/test_symbols.py`
- `tests/market_data/test_registry.py`
- `tests/market_data/test_cn_akshare_provider.py`
- `tests/market_data/test_collector.py`
- `tests/test_market_data_facade.py`
- `tests/test_market_routes.py`
- `tests/backtesting/test_benchmarks.py`

### Modify

- `pyproject.toml`
- `src/data/cache.py`
- `src/tools/api.py`
- `src/backtesting/benchmarks.py`
- `src/backtesting/engine.py`
- `app/backend/main.py`
- `app/backend/routes/__init__.py`
- `app/backend/models/schemas.py`
- `app/backend/services/backtest_service.py`
- `app/frontend/package.json`
- `app/frontend/src/services/api.ts`
- `app/frontend/src/services/types.ts`
- `app/frontend/src/components/panels/bottom/bottom-panel.tsx`
- `app/frontend/src/components/panels/bottom/tabs/index.ts`
- `app/frontend/src/components/panels/bottom/tabs/output-tab.tsx`
- `app/frontend/src/components/panels/bottom/tabs/regular-output.tsx`
- `app/frontend/src/contexts/layout-context.tsx`
- `docs/architecture.md`
- `README.md`
- `README.zh-CN.md`

## Verification Environment

- Python tests: `uv run python -m pytest ... -v`
- Frontend verification: `npm install` then `npm run build` in `app/frontend`
- If Poetry is available in the implementation environment, `poetry run pytest` is equivalent, but do not block on a missing Poetry binary.

### Task 1: Build The Market-Data Backbone

**Files:**
- Create: `src/market_data/__init__.py`
- Create: `src/market_data/config.py`
- Create: `src/market_data/symbols.py`
- Create: `src/market_data/interface.py`
- Create: `src/market_data/providers/__init__.py`
- Create: `src/market_data/providers/base.py`
- Create: `src/market_data/providers/registry.py`
- Create: `src/market_data/providers/financial_datasets_provider.py`
- Test: `tests/market_data/test_symbols.py`
- Test: `tests/market_data/test_registry.py`

- [ ] **Step 1: Write the failing symbol and registry tests**

```python
from src.market_data.symbols import is_cn_symbol, normalize_symbol
from src.market_data.interface import get_provider_chain


def test_normalize_symbol_adds_cn_suffix():
    assert normalize_symbol("600519") == "600519.SH"
    assert normalize_symbol("000001") == "000001.SZ"


def test_cn_prices_use_cn_chain_first():
    assert get_provider_chain("600519.SH", "prices")[:3] == ["cn_akshare", "cn_baostock", "financial_datasets"]
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `uv run python -m pytest tests/market_data/test_symbols.py tests/market_data/test_registry.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.market_data'`

- [ ] **Step 3: Implement the typed provider abstraction, symbol helpers, and chain registry**

```python
# src/market_data/symbols.py
import re

_CN = re.compile(r"^\d{6}(?:\.(?:SH|SZ|BJ|SS))?$")


def is_cn_symbol(symbol: str) -> bool:
    return bool(_CN.match(symbol.strip().upper()))


def normalize_symbol(raw: str) -> str:
    s = raw.strip().upper()
    code = s.split(".")[0]
    if not code.isdigit() or len(code) != 6:
        return s
    if "." in s:
        return f"{code}.{'SH' if s.endswith('.SS') else s.split('.')[-1]}"
    return f"{code}.SH" if code.startswith(("5", "6", "9")) else f"{code}.SZ"
```

```python
# src/market_data/config.py / interface.py / providers/registry.py
DEFAULT_VENDOR_ORDER = {
    "cn": {"prices": ["cn_akshare", "cn_baostock", "financial_datasets"]},
    "default": {"prices": ["financial_datasets"]},
}


def get_provider_chain(symbol: str, category: str) -> list[str]:
    market_key = "cn" if is_cn_symbol(symbol) else "default"
    return DEFAULT_VENDOR_ORDER.get(market_key, {}).get(category, [])
```

- [ ] **Step 4: Run the focused tests to verify the backbone passes**

Run: `uv run python -m pytest tests/market_data/test_symbols.py tests/market_data/test_registry.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the backbone slice**

```bash
git add src/market_data tests/market_data
git commit -m "feat: add market data backbone for A-share routing"
```

### Task 2: Implement CN Providers, Trade Calendar, And Collector

**Files:**
- Create: `src/market_data/trade_calendar.py`
- Create: `src/market_data/collector.py`
- Create: `src/market_data/providers/cn_akshare_provider.py`
- Create: `src/market_data/providers/cn_baostock_provider.py`
- Modify: `src/data/cache.py`
- Modify: `pyproject.toml`
- Test: `tests/market_data/test_cn_akshare_provider.py`
- Test: `tests/market_data/test_collector.py`

- [ ] **Step 1: Write failing provider and collector tests**

```python
from src.data.models import Price
from src.market_data.collector import MarketDataCollector
from src.market_data.providers.cn_akshare_provider import CNAkshareProvider


def test_akshare_prices_map_dataframe_to_price_models(monkeypatch):
    import pandas as pd

    monkeypatch.setattr(
        "src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist",
        lambda **_: pd.DataFrame([{"日期": "2024-01-02", "开盘": 10, "收盘": 11, "最高": 12, "最低": 9, "成交量": 100}]),
    )
    prices = CNAkshareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31")
    assert prices[0].close == 11


def test_collector_reuses_cached_bundle():
    class StubProvider:
        name = "cn_akshare"
        calls = 0
        def get_prices(self, *_): self.calls += 1; return [Price(open=1, close=2, high=3, low=1, volume=10, time="2024-01-02")]
        def get_financial_metrics(self, *_ , **__): return []
        def get_company_news(self, *_ , **__): return []
        def get_insider_trades(self, *_ , **__): return []

    stub = StubProvider()
    collector = MarketDataCollector(provider_overrides={"cn_akshare": stub})
    collector.collect_for_symbol("600519.SH", "2024-01-01", "2024-01-31")
    collector.collect_for_symbol("600519.SH", "2024-01-01", "2024-01-31")
    assert stub.calls == 1
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `uv run python -m pytest tests/market_data/test_cn_akshare_provider.py tests/market_data/test_collector.py -v`  
Expected: FAIL because the CN providers and collector do not exist yet

- [ ] **Step 3: Add vendor implementations, trade-calendar helpers, cache extensions, and the collector**

```toml
[tool.poetry.dependencies]
akshare = "^1.16.80"
baostock = "^0.8.9"
stockstats = "^0.6.5"
```

```python
# src/market_data/trade_calendar.py / providers/cn_akshare_provider.py / collector.py
import akshare as ak


def is_cn_trading_day(day: str) -> bool: ...


class CNAkshareProvider(BaseMarketDataProvider):
    name = "cn_akshare"
    def get_prices(self, symbol: str, start_date: str, end_date: str) -> list[Price]: ...
    def search_securities(self, query: str) -> list[dict]: ...
    def get_realtime_quotes(self, symbols: list[str]) -> dict[str, dict]: ...


class CNBaoStockProvider(BaseMarketDataProvider):
    name = "cn_baostock"
    def get_prices(self, symbol: str, start_date: str, end_date: str) -> list[Price]: ...


class MarketDataCollector:
    def __init__(self, provider_overrides: dict | None = None): ...
    def collect_for_symbol(self, symbol: str, start_date: str, end_date: str) -> dict: ...
```

- [ ] **Step 4: Run the focused tests to verify the provider slice passes**

Run: `uv run python -m pytest tests/market_data/test_cn_akshare_provider.py tests/market_data/test_collector.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the provider slice**

```bash
git add pyproject.toml src/market_data src/data/cache.py tests/market_data
git commit -m "feat: add A-share providers and market data collector"
```

### Task 3: Route Existing Agents And Backtests Through The Compatibility Facade

**Files:**
- Modify: `src/tools/api.py`
- Modify: `src/backtesting/benchmarks.py`
- Modify: `src/backtesting/engine.py`
- Modify: `app/backend/services/backtest_service.py`
- Test: `tests/test_market_data_facade.py`
- Test: `tests/backtesting/test_benchmarks.py`

- [ ] **Step 1: Write failing facade and benchmark tests**

```python
from src.data.models import Price
from src.tools import api
from src.backtesting.benchmarks import get_default_benchmark_ticker


def test_get_prices_routes_cn_symbols_to_market_data(monkeypatch):
    monkeypatch.setattr(api, "_get_market_data_prices", lambda *_, **__: [Price(open=1, close=2, high=3, low=1, volume=10, time="2024-01-02")])
    assert api.get_prices("600519.SH", "2024-01-01", "2024-01-31")[0].close == 2


def test_cn_universe_defaults_to_hs300():
    assert get_default_benchmark_ticker(["600519.SH", "000001.SZ"]) == "000300.SH"
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `uv run python -m pytest tests/test_market_data_facade.py tests/backtesting/test_benchmarks.py -v`  
Expected: FAIL because the facade helper and benchmark selector do not exist yet

- [ ] **Step 3: Refactor `src/tools/api.py` so existing call sites automatically route CN symbols into the new pipeline**

```python
from src.market_data.interface import get_company_news_for_symbol, get_financial_metrics_for_symbol, get_insider_trades_for_symbol, get_prices_for_symbol, is_cn_market_symbol


def _get_market_data_prices(ticker: str, start_date: str, end_date: str, api_key: str = None):
    return get_prices_for_symbol(ticker, start_date, end_date)


def get_prices(ticker: str, start_date: str, end_date: str, api_key: str = None):
    if is_cn_market_symbol(ticker):
        return _get_market_data_prices(ticker, start_date, end_date, api_key=api_key)
    return _get_legacy_prices(ticker, start_date, end_date, api_key=api_key)


def get_default_benchmark_ticker(tickers: list[str]) -> str:
    return "000300.SH" if tickers and all(is_cn_market_symbol(t) for t in tickers) else "SPY"
```

- [ ] **Step 4: Run the focused tests to verify the compatibility layer passes**

Run: `uv run python -m pytest tests/test_market_data_facade.py tests/backtesting/test_benchmarks.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the compatibility slice**

```bash
git add src/tools/api.py src/backtesting/benchmarks.py src/backtesting/engine.py app/backend/services/backtest_service.py tests/test_market_data_facade.py tests/backtesting/test_benchmarks.py
git commit -m "feat: route CN symbols through market data facade"
```

### Task 4: Add FastAPI Market Endpoints For Search, K-Line, And Quotes

**Files:**
- Create: `app/backend/routes/market.py`
- Modify: `app/backend/routes/__init__.py`
- Modify: `app/backend/models/schemas.py`
- Modify: `app/backend/main.py`
- Test: `tests/test_market_routes.py`

- [ ] **Step 1: Write failing route tests**

```python
from fastapi.testclient import TestClient
from app.backend.main import app


def test_market_kline_returns_candles(monkeypatch):
    monkeypatch.setattr("app.backend.routes.market.get_kline_payload", lambda *_, **__: {"symbol": "600519.SH", "candles": [{"time": "2024-01-02", "open": 10, "high": 12, "low": 9, "close": 11, "volume": 100}]})
    response = TestClient(app).get("/market/kline", params={"symbol": "600519.SH", "start_date": "2024-01-01", "end_date": "2024-01-31"})
    assert response.status_code == 200
    assert response.json()["candles"][0]["close"] == 11
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `uv run python -m pytest tests/test_market_routes.py -v`  
Expected: FAIL because the `market` router and schemas are missing

- [ ] **Step 3: Add backend contracts and route handlers**

```python
class KlineCandle(BaseModel): ...
class KlineResponse(BaseModel): ...
class MarketSearchItem(BaseModel): ...
class RealtimeQuoteItem(BaseModel): ...


router = APIRouter(prefix="/market")


@router.get("/stock-search")
async def stock_search(query: str): ...


@router.get("/kline")
async def market_kline(symbol: str, start_date: str, end_date: str, interval: str = "1d"): ...


@router.get("/realtime-quotes")
async def realtime_quotes(symbols: str): ...
```

- [ ] **Step 4: Run the focused tests to verify the market API passes**

Run: `uv run python -m pytest tests/test_market_routes.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the backend API slice**

```bash
git add app/backend/routes/market.py app/backend/routes/__init__.py app/backend/models/schemas.py app/backend/main.py tests/test_market_routes.py
git commit -m "feat: add market search, kline, and realtime quote endpoints"
```

### Task 5: Add The Frontend K-Line Tab And Shared Ticker Selection

**Files:**
- Create: `app/frontend/src/components/panels/bottom/tabs/kline-tab.tsx`
- Modify: `app/frontend/package.json`
- Modify: `app/frontend/src/services/api.ts`
- Modify: `app/frontend/src/services/types.ts`
- Modify: `app/frontend/src/components/panels/bottom/bottom-panel.tsx`
- Modify: `app/frontend/src/components/panels/bottom/tabs/index.ts`
- Modify: `app/frontend/src/components/panels/bottom/tabs/output-tab.tsx`
- Modify: `app/frontend/src/components/panels/bottom/tabs/regular-output.tsx`
- Modify: `app/frontend/src/contexts/layout-context.tsx`

- [ ] **Step 1: Add the tab wiring first so the build fails on missing market types and chart dependency**

```tsx
export { KlineTab } from '@/components/panels/bottom/tabs/kline-tab';
<TabsTrigger value="kline">K 线</TabsTrigger>
<TabsContent value="kline"><KlineTab className="h-full" /></TabsContent>
```

- [ ] **Step 2: Run the frontend build to verify the missing pieces fail loudly**

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: FAIL with missing `KlineTab`, missing market request types, and missing `lightweight-charts`

- [ ] **Step 3: Add the market service/types, shared selected-ticker state, and chart tab**

```json
{ "dependencies": { "lightweight-charts": "^5.0.8" } }
```

```ts
export interface KlineCandle { time: string; open: number; high: number; low: number; close: number; volume: number }
export interface KlineResponse { symbol: string; candles: KlineCandle[] }
getKline: async (symbol: string, startDate: string, endDate: string): Promise<KlineResponse> => { ... }
```

```tsx
const [selectedMarketSymbol, setSelectedMarketSymbol] = useState<string | null>(null)
api.getKline(selectedMarketSymbol, '2024-01-01', new Date().toISOString().slice(0, 10))
const chart = createChart(containerRef.current!, { autoSize: true })
```

- [ ] **Step 4: Install the new frontend dependency and run the production build**

Run: `npm install`  
Workdir: `app/frontend`

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 5: Commit the frontend slice**

```bash
git add app/frontend/package.json app/frontend/src/services/api.ts app/frontend/src/services/types.ts app/frontend/src/contexts/layout-context.tsx app/frontend/src/components/panels/bottom/bottom-panel.tsx app/frontend/src/components/panels/bottom/tabs
git commit -m "feat: add A-share kline tab to bottom panel"
```

### Task 6: Update Documentation And Run Focused Verification

**Files:**
- Modify: `docs/architecture.md`
- Modify: `README.md`
- Modify: `README.zh-CN.md`

- [ ] **Step 1: Document the new market-data layering**

```markdown
- `src/market_data/` handles symbol normalization, providers, and collection
- `src/tools/api.py` remains the compatibility facade used by agents/backtests
- `app/backend/routes/market.py` exposes `stock-search`, `kline`, and `realtime-quotes`
- the bottom panel's `K 线` tab renders the selected symbol
```

- [ ] **Step 2: Run the full focused verification suite**

Run: `uv run python -m pytest tests/market_data/test_symbols.py tests/market_data/test_registry.py tests/market_data/test_cn_akshare_provider.py tests/market_data/test_collector.py tests/test_market_data_facade.py tests/test_market_routes.py tests/backtesting/test_benchmarks.py -v`  
Expected: PASS

Run: `npm run build`  
Workdir: `app/frontend`  
Expected: PASS

- [ ] **Step 3: Commit the docs and verification slice**

```bash
git add docs/architecture.md README.md README.zh-CN.md
git commit -m "docs: document A-share market data and kline workflow"
```

## Self-Review

- Provider layering, collector, compatibility facade, backend routes, frontend K-line tab, and docs all map to at least one task.
- The plan is grounded in this repository's actual file layout, not the reference repo's layout.
- Verification commands use tools that work in this environment today.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-04-15-ashare-dataflow-kline-migration.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
