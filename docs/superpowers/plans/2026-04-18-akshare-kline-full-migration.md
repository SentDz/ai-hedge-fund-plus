# AkShare K-Line Full Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the remaining Tushare-dependent A-share K-line path with an AkShare-only implementation that serves real daily, weekly, monthly, and minute candles without requiring `TUSHARE_TOKEN`.

**Architecture:** Keep the existing backend boundary intact: `app/backend/routes/market.py` calls `src/market_data/kline_service.py`, which uses `src/market_data/interface.py` and the provider registry. Expand `CNAkshareProvider` so it truthfully supports all advertised K-line intervals using `ak.stock_zh_a_hist` for day/week/month and `ak.stock_zh_a_hist_min_em` for minute bars, then pin the strict K-line source policy to `cn_akshare` and remove the Tushare provider, dependency, tests, and docs references. Avoid touching unrelated frontend code unless the backend contract changes.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic, pandas, AkShare, pytest, Poetry

---

## I'm using the writing-plans skill to create the implementation plan.

## Scope Check

- This plan covers one subsystem: the China market data path centered on `src/market_data/` and the `/market/kline` backend endpoint.
- The target is scheme three: full AkShare replacement for the currently advertised K-line intervals `1d`, `1w`, `1M`, `1m`, `5m`, `15m`, `30m`, and `60m`.
- The target is not a general market-data rewrite. Non-CN data, agent logic, and unrelated frontend code stay as-is.
- The backend response shape for `/market/kline` should remain stable if possible so the existing frontend can continue to work without a coordinated UI rewrite.
- The migration should remove the need for `TUSHARE_TOKEN` entirely. Once complete, the repo should not import or register the Tushare provider anywhere in the runtime path.

## Explicit Decisions

- K-line approved source becomes `cn_akshare` only.
- CN prices, realtime quotes, and search all prefer `cn_akshare`; `cn_baostock` remains a non-K-line fallback for generic CN price collection where the existing interface already supports fallback.
- Daily, weekly, and monthly bars come directly from `ak.stock_zh_a_hist` using `period="daily" | "weekly" | "monthly"`.
- Minute bars come from `ak.stock_zh_a_hist_min_em` using `period="1" | "5" | "15" | "30" | "60"`.
- Non-minute requests keep the existing `adjust="qfq"` default from `app/backend/routes/market.py`; minute requests keep `adjust=None`.
- `build_kline_payload()` continues to enforce `strict_source=True` so `/market/kline` never silently falls back to a non-approved provider.

## File Structure

### Modify

- `pyproject.toml`
- `.env.example`
- `README.md`
- `README.zh-CN.md`
- `src/market_data/config.py`
- `src/market_data/kline_source_policy.py`
- `src/market_data/kline_service.py`
- `src/market_data/providers/cn_akshare_provider.py`
- `src/market_data/providers/registry.py`
- `tests/market_data/test_cn_akshare_provider.py`
- `tests/market_data/test_kline_service.py`
- `tests/market_data/test_kline_source_policy.py`
- `tests/market_data/test_registry.py`
- `tests/test_market_routes.py`

### Delete

- `src/market_data/providers/cn_tushare_provider.py`
- `tests/market_data/test_cn_tushare_provider.py`

## Verification Environment

- Backend focused tests: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_source_policy.py .\\tests\\market_data\\test_cn_akshare_provider.py .\\tests\\market_data\\test_kline_service.py .\\tests\\market_data\\test_registry.py .\\tests\\test_market_routes.py -v`
- Broader market-data regression: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data .\\tests\\test_market_routes.py -v`

### Task 1: Re-pin K-Line Source Policy And CN Vendor Order To AkShare

**Files:**
- Modify: `src/market_data/kline_source_policy.py`
- Modify: `src/market_data/config.py`
- Modify: `tests/market_data/test_kline_source_policy.py`
- Modify: `tests/market_data/test_registry.py`

- [ ] **Step 1: Write the failing policy and vendor-order tests**

```python
from src.market_data.kline_source_policy import (
    APPROVED_KLINE_SOURCES,
    assert_kline_source_allowed,
    get_kline_source_mode,
)


def test_kline_source_policy_allows_akshare_only_by_default():
    assert APPROVED_KLINE_SOURCES == {"cn_akshare"}
    assert get_kline_source_mode() == "strict"
    assert_kline_source_allowed("cn_akshare")


def test_kline_source_policy_rejects_non_approved_sources():
    try:
        assert_kline_source_allowed("cn_baostock")
    except ValueError as exc:
        assert "not approved for K-line rendering" in str(exc)
    else:
        raise AssertionError("Expected strict policy rejection")
```

```python
from src.market_data.interface import get_provider_chain


def test_cn_prices_use_akshare_first():
    assert get_provider_chain("600519.SH", "prices") == [
        "cn_akshare",
        "cn_baostock",
        "financial_datasets",
    ]


def test_cn_realtime_and_search_use_akshare_only():
    assert get_provider_chain("600519.SH", "realtime_quotes") == ["cn_akshare"]
    assert get_provider_chain("600519.SH", "search") == ["cn_akshare"]
```

- [ ] **Step 2: Run the focused tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_source_policy.py .\\tests\\market_data\\test_registry.py -v`  
Expected: FAIL because the repo still approves `cn_tushare` and the CN vendor order still contains Tushare.

- [ ] **Step 3: Implement the AkShare-only K-line policy and vendor order**

```python
# src/market_data/kline_source_policy.py
from __future__ import annotations

import os

APPROVED_KLINE_SOURCES = {"cn_akshare"}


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
        "prices": ["cn_akshare", "cn_baostock", "financial_datasets"],
        "financial_metrics": ["cn_akshare", "financial_datasets"],
        "news": ["cn_akshare", "financial_datasets"],
        "insider_trades": ["cn_akshare", "financial_datasets"],
        "realtime_quotes": ["cn_akshare"],
        "search": ["cn_akshare"],
    },
    "default": {
        "prices": ["financial_datasets"],
        "financial_metrics": ["financial_datasets"],
        "news": ["financial_datasets"],
        "insider_trades": ["financial_datasets"],
        "realtime_quotes": [],
        "search": [],
    },
}
```

- [ ] **Step 4: Run the focused tests to verify the policy passes**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_source_policy.py .\\tests\\market_data\\test_registry.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the policy slice**

```bash
git add src/market_data/kline_source_policy.py src/market_data/config.py tests/market_data/test_kline_source_policy.py tests/market_data/test_registry.py
git commit -m "feat: switch cn kline policy to akshare"
```

### Task 2: Expand `CNAkshareProvider` To All Advertised K-Line Intervals

**Files:**
- Modify: `src/market_data/providers/cn_akshare_provider.py`
- Modify: `tests/market_data/test_cn_akshare_provider.py`

- [ ] **Step 1: Write the failing provider tests for weekly and minute bars**

```python
import pandas as pd
import pytest

from src.market_data.providers.cn_akshare_provider import CNAkshareProvider


def test_akshare_weekly_prices_use_hist_endpoint(monkeypatch):
    captured = {}

    def _stub_hist(**kwargs):
        captured.update(kwargs)
        return pd.DataFrame(
            [
                {
                    "\u65e5\u671f": "2024-01-05",
                    "\u5f00\u76d8": 10,
                    "\u6536\u76d8": 11,
                    "\u6700\u9ad8": 12,
                    "\u6700\u4f4e": 9,
                    "\u6210\u4ea4\u91cf": 100,
                }
            ]
        )

    monkeypatch.setattr("src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist", _stub_hist)

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-01",
        "2024-01-31",
        interval="1w",
        adjust="qfq",
    )

    assert captured == {
        "symbol": "600519",
        "period": "weekly",
        "start_date": "20240101",
        "end_date": "20240131",
        "adjust": "qfq",
    }
    assert prices[0].time == "2024-01-05"
    assert prices[0].close == 11.0
```

```python
def test_akshare_minute_prices_use_hist_min_endpoint(monkeypatch):
    captured = {}

    def _stub_hist_min(**kwargs):
        captured.update(kwargs)
        return pd.DataFrame(
            [
                {
                    "\u65f6\u95f4": "2024-01-03 09:35:00",
                    "\u5f00\u76d8": 10,
                    "\u6536\u76d8": 11,
                    "\u6700\u9ad8": 12,
                    "\u6700\u4f4e": 9,
                    "\u6210\u4ea4\u91cf": 100,
                }
            ]
        )

    monkeypatch.setattr("src.market_data.providers.cn_akshare_provider.ak.stock_zh_a_hist_min_em", _stub_hist_min)

    prices = CNAkshareProvider().get_prices(
        "600519.SH",
        "2024-01-03",
        "2024-01-03",
        interval="5m",
        adjust=None,
    )

    assert captured == {
        "symbol": "600519",
        "start_date": "2024-01-03 00:00:00",
        "end_date": "2024-01-03 23:59:59",
        "period": "5",
        "adjust": "",
    }
    assert prices[0].time == "2024-01-03 09:35:00"
    assert prices[0].volume == 100
```

```python
def test_akshare_provider_rejects_unknown_interval():
    with pytest.raises(ValueError, match="Unsupported interval"):
        CNAkshareProvider().get_prices("600519.SH", "2024-01-01", "2024-01-31", interval="2h")
```

- [ ] **Step 2: Run the focused provider tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_cn_akshare_provider.py -v`  
Expected: FAIL because `CNAkshareProvider` currently only supports `1d`.

- [ ] **Step 3: Implement direct AkShare support for day/week/month and minute intervals**

```python
# src/market_data/providers/cn_akshare_provider.py
DAY_INTERVAL_MAP = {"1d": "daily", "1w": "weekly", "1M": "monthly"}
MINUTE_INTERVAL_MAP = {"1m": "1", "5m": "5", "15m": "15", "30m": "30", "60m": "60"}


def _normalize_adjust(adjust: str | None) -> str:
    return adjust or ""


def _normalize_boundary(value: str, *, end_of_day: bool) -> str:
    if " " in value:
        return value
    suffix = "23:59:59" if end_of_day else "00:00:00"
    return f"{value} {suffix}"


class CNAkshareProvider(BaseMarketDataProvider):
    @staticmethod
    def _normalize_frame(dataframe: pd.DataFrame) -> pd.DataFrame:
        if dataframe is None or dataframe.empty:
            return pd.DataFrame()

        column_map = {
            "\u65e5\u671f": "time",
            "\u65f6\u95f4": "time",
            "date": "time",
            "Date": "time",
            "time": "time",
            "\u5f00\u76d8": "open",
            "open": "open",
            "Open": "open",
            "\u6536\u76d8": "close",
            "close": "close",
            "Close": "close",
            "\u6700\u9ad8": "high",
            "high": "high",
            "High": "high",
            "\u6700\u4f4e": "low",
            "low": "low",
            "Low": "low",
            "\u6210\u4ea4\u91cf": "volume",
            "volume": "volume",
            "Volume": "volume",
        }
        frame = dataframe.rename(columns=column_map).copy()
        required_columns = ["time", "open", "close", "high", "low", "volume"]
        missing_columns = [column for column in required_columns if column not in frame.columns]
        if missing_columns:
            raise ValueError(f"AkShare price dataframe missing columns: {missing_columns}")

        frame = frame[required_columns]
        for column in ("open", "close", "high", "low", "volume"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = frame.dropna(subset=required_columns).sort_values("time").reset_index(drop=True)
        return frame

    def get_prices(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        adjust: str | None = None,
    ) -> list[Price]:
        normalized_symbol = self._normalize_code(symbol)

        if interval in DAY_INTERVAL_MAP:
            dataframe = ak.stock_zh_a_hist(
                symbol=normalized_symbol,
                period=DAY_INTERVAL_MAP[interval],
                start_date=start_date.replace("-", ""),
                end_date=end_date.replace("-", ""),
                adjust=_normalize_adjust(adjust),
            )
            frame = self._normalize_frame(dataframe)
            frame["time"] = pd.to_datetime(frame["time"], errors="coerce").dt.strftime("%Y-%m-%d")
        elif interval in MINUTE_INTERVAL_MAP:
            dataframe = ak.stock_zh_a_hist_min_em(
                symbol=normalized_symbol,
                start_date=_normalize_boundary(start_date, end_of_day=False),
                end_date=_normalize_boundary(end_date, end_of_day=True),
                period=MINUTE_INTERVAL_MAP[interval],
                adjust=_normalize_adjust(adjust),
            )
            frame = self._normalize_frame(dataframe)
            frame["time"] = pd.to_datetime(frame["time"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
        else:
            raise ValueError(f"Unsupported interval for provider: {interval}")

        return [
            Price(
                open=float(row.open),
                close=float(row.close),
                high=float(row.high),
                low=float(row.low),
                volume=int(float(row.volume)),
                time=row.time,
            )
            for row in frame.itertuples(index=False)
        ]
```

- [ ] **Step 4: Run the focused provider tests to verify they pass**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_cn_akshare_provider.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the provider slice**

```bash
git add src/market_data/providers/cn_akshare_provider.py tests/market_data/test_cn_akshare_provider.py
git commit -m "feat: add full interval support to akshare provider"
```

### Task 3: Keep The K-Line Service Strict While Switching It To AkShare

**Files:**
- Modify: `src/market_data/kline_service.py`
- Modify: `tests/market_data/test_kline_service.py`
- Modify: `tests/test_market_routes.py`

- [ ] **Step 1: Write the failing service and route tests**

```python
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
```

```python
from fastapi.testclient import TestClient

from app.backend.main import app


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
    assert response.json()["source"] == "cn_akshare"
```

- [ ] **Step 2: Run the focused K-line tests to verify they fail**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\test_market_routes.py -v`  
Expected: FAIL because the tests still assume the Tushare-approved path.

- [ ] **Step 3: Keep the current K-line service contract, but pin it to the AkShare approval set**

```python
# src/market_data/kline_service.py
from __future__ import annotations

from src.market_data.interface import get_prices_for_symbol_with_source
from src.market_data.kline_source_policy import (
    APPROVED_KLINE_SOURCES,
    assert_kline_source_allowed,
)
from src.market_data.reconciliation import reconcile_ohlcv_row
from src.market_data.symbols import normalize_symbol

SUPPORTED_KLINE_INTERVALS = {"1d", "1w", "1M", "1m", "5m", "15m", "30m", "60m"}


def build_kline_payload(
    symbol: str,
    start_date: str,
    end_date: str,
    interval: str = "1d",
    adjust: str | None = "qfq",
    baseline_rows: list[dict] | None = None,
) -> dict:
    normalized = normalize_symbol(symbol)
    if interval not in SUPPORTED_KLINE_INTERVALS:
        raise ValueError(f"Unsupported K-line interval: {interval}")

    prices, source = get_prices_for_symbol_with_source(
        normalized,
        start_date,
        end_date,
        interval=interval,
        adjust=adjust,
        provider_names=sorted(APPROVED_KLINE_SOURCES),
        strict_source=True,
    )
    assert_kline_source_allowed(source)

    candles = [
        {
            "time": price.time,
            "open": price.open,
            "high": price.high,
            "low": price.low,
            "close": price.close,
            "volume": price.volume,
        }
        for price in prices
    ]

    if baseline_rows is not None:
        if len(baseline_rows) != len(candles):
            raise ValueError("K-line reconciliation failed due to row-count mismatch")
        for candle, baseline in zip(candles, baseline_rows):
            reconciliation = reconcile_ohlcv_row(candle, baseline)
            if not reconciliation["passed"]:
                raise ValueError("K-line reconciliation failed")

    return {
        "symbol": normalized,
        "interval": interval,
        "adjust": adjust,
        "source": source,
        "candles": candles,
    }
```

- [ ] **Step 4: Run the focused K-line tests to verify they pass**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_service.py .\\tests\\test_market_routes.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the strict AkShare K-line slice**

```bash
git add src/market_data/kline_service.py tests/market_data/test_kline_service.py tests/test_market_routes.py
git commit -m "feat: pin kline service to akshare"
```

### Task 4: Remove Tushare From The Runtime Registry And Dependency Graph

**Files:**
- Modify: `src/market_data/providers/registry.py`
- Modify: `pyproject.toml`
- Delete: `src/market_data/providers/cn_tushare_provider.py`
- Delete: `tests/market_data/test_cn_tushare_provider.py`
- Modify: `tests/market_data/test_registry.py`

- [ ] **Step 1: Write the failing registry test**

```python
from src.market_data.providers.registry import PROVIDER_REGISTRY, get_provider


def test_registry_bootstraps_akshare_and_excludes_tushare():
    PROVIDER_REGISTRY.clear()

    akshare_provider = get_provider("cn_akshare")

    assert akshare_provider is not None
    assert akshare_provider.name == "cn_akshare"
    assert get_provider("cn_tushare") is None
```

- [ ] **Step 2: Run the focused registry test to verify it fails**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_registry.py -v`  
Expected: FAIL because the registry still imports and registers `CNTushareProvider`.

- [ ] **Step 3: Remove Tushare from the registry and Poetry dependencies**

```python
# src/market_data/providers/registry.py
from __future__ import annotations

from src.market_data.providers.base import BaseMarketDataProvider

PROVIDER_REGISTRY: dict[str, BaseMarketDataProvider] = {}


def register_provider(provider: BaseMarketDataProvider) -> BaseMarketDataProvider:
    PROVIDER_REGISTRY[provider.name] = provider
    return provider


def get_provider(name: str) -> BaseMarketDataProvider | None:
    if not PROVIDER_REGISTRY:
        _bootstrap_registry()
    return PROVIDER_REGISTRY.get(name)


def _bootstrap_registry() -> None:
    from src.market_data.providers.cn_akshare_provider import CNAkshareProvider
    from src.market_data.providers.cn_baostock_provider import CNBaoStockProvider
    from src.market_data.providers.financial_datasets_provider import FinancialDatasetsProvider

    register_provider(CNAkshareProvider())
    register_provider(CNBaoStockProvider())
    register_provider(FinancialDatasetsProvider())
```

```toml
# pyproject.toml
[tool.poetry.dependencies]
python = "^3.11"
langchain = "^0.3.7"
langchain-anthropic = "0.3.5"
langchain-groq = "0.2.3"
langchain-openai = "^0.3.5"
langchain-deepseek = "^0.1.2"
langchain-ollama = "0.3.6"
langgraph = "0.2.56"
pandas = "^2.1.0"
numpy = "^1.24.0"
python-dotenv = "1.0.0"
matplotlib = "^3.9.2"
tabulate = "^0.9.0"
colorama = "^0.4.6"
questionary = "^2.1.0"
rich = "^13.9.4"
langchain-google-genai = "^2.0.11"
fastapi = {extras = ["standard"], version = "^0.104.0"}
fastapi-cli = "^0.0.7"
pydantic = "^2.4.2"
httpx = "^0.27.0"
sqlalchemy = "^2.0.22"
alembic = "^1.12.0"
langchain-gigachat = "^0.3.12"
langchain-xai = "^0.2.5"
akshare = "^1.16.80"
baostock = "^0.8.9"
stockstats = "^0.6.5"
```

```text
Delete these files entirely:
- src/market_data/providers/cn_tushare_provider.py
- tests/market_data/test_cn_tushare_provider.py
```

- [ ] **Step 4: Run the focused registry tests to verify they pass**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_registry.py -v`  
Expected: PASS

- [ ] **Step 5: Commit the Tushare removal slice**

```bash
git add src/market_data/providers/registry.py pyproject.toml tests/market_data/test_registry.py
git rm src/market_data/providers/cn_tushare_provider.py tests/market_data/test_cn_tushare_provider.py
git commit -m "refactor: remove tushare market data provider"
```

### Task 5: Remove User-Facing Tushare Setup And Document The AkShare Mapping

**Files:**
- Modify: `.env.example`
- Modify: `README.md`
- Modify: `README.zh-CN.md`

- [ ] **Step 1: Write the failing documentation expectations as a checklist**

```text
Checklist:
1. `.env.example` must not mention `TUSHARE_TOKEN`.
2. `README.md` China market data section must describe AkShare as the K-line source.
3. `README.md` must not say `/market/kline` requires a Tushare token.
4. `README.zh-CN.md` must remove the sample `TUSHARE_TOKEN`.
5. `README.zh-CN.md` K-line source section must describe AkShare-backed day/week/month/minute support.
```

- [ ] **Step 2: Verify the checklist fails against the current repo**

Run: `Get-ChildItem .env.example,README.md,README.zh-CN.md | Select-String -Pattern 'TUSHARE|Tushare|tushare' -CaseSensitive:$false`  
Expected: output still shows multiple Tushare references in the environment sample and both READMEs.

- [ ] **Step 3: Rewrite the env sample and README sections to match the AkShare-only design**

```dotenv
# .env.example
# For getting financial data to power the hedge fund
# Get your Financial Datasets API key from https://financialdatasets.ai/
FINANCIAL_DATASETS_API_KEY=your-financial-datasets-api-key

# For running LLMs hosted by openai (GPT 5, etc.)
OPENAI_API_KEY=your-openai-api-key

# For running LLMs hosted by anthropic (claude-4-sonnet, claude-4.1-opus, etc.)
ANTHROPIC_API_KEY=your-anthropic-api-key

# For running LLMs hosted by deepseek (deepseek-chat, deepseek-reasoner, etc.)
DEEPSEEK_API_KEY=your-deepseek-api-key

# For running LLMs hosted by groq (deepseek, llama3, etc.)
GROQ_API_KEY=your-groq-api-key

# For running LLMs hosted by gemini (gemini-2.5-flash, gemini-2.5-pro)
GOOGLE_API_KEY=your-google-api-key

# For running LLMs hosted by xAI (Grok 4, etc.)
XAI_API_KEY=your-xai-api-key

# For running LLM GigaChat
GIGACHAT_API_KEY=your-gigachat-api-key

# For running LLMs hosted by OpenRouter
OPENROUTER_API_KEY=your-openrouter-api-key

# For running LLMs hosted by Microsoft Azure OpenAI (gpt-4o, gpt-4o-mini, etc.)
AZURE_OPENAI_API_KEY=your-azure-openai-api-key
AZURE_OPENAI_ENDPOINT=your-azure-openai-endpoint
AZURE_OPENAI_DEPLOYMENT_NAME=your-azure-openai-deployment-name
```

```markdown
## China Market Data Support

This fork includes an A-share focused market data layer for the web application and backtesting workflows.

- CN tickers are normalized automatically, so inputs such as `600519`, `600519.SH`, and `600519.SS` resolve to the same symbol.
- The market data facade routes CN K-line data through `AkShare` and leaves non-CN symbols on the existing default path.
- Poetry dependencies include `akshare` and `baostock` for CN market integrations.

### K-line source policy

- Approved production source: `AkShare`
- Daily / weekly / monthly A-share K-line: `stock_zh_a_hist`
- Minute K-line (`1m`, `5m`, `15m`, `30m`, `60m`): `stock_zh_a_hist_min_em`
- `/market/kline` does not require `TUSHARE_TOKEN`
- `/market/kline` still rejects unapproved providers instead of silently switching sources
```

```markdown
## 中国市场数据支持

- A 股 K 线默认使用 `AkShare`，用户无需注册 `Tushare Pro`
- 日线、周线、月线使用 `stock_zh_a_hist`
- 分钟线（`1m`、`5m`、`15m`、`30m`、`60m`）使用 `stock_zh_a_hist_min_em`
- `/market/kline` 仍然只接受批准的数据源，不会静默切换到未批准来源
```

- [ ] **Step 4: Re-run the documentation check to verify it passes**

Run: `Get-ChildItem .env.example,README.md,README.zh-CN.md | Select-String -Pattern 'TUSHARE|Tushare|tushare' -CaseSensitive:$false`  
Expected: no matches

- [ ] **Step 5: Commit the docs slice**

```bash
git add .env.example README.md README.zh-CN.md
git commit -m "docs: remove tushare setup from cn market guide"
```

### Task 6: Run The Full Market-Data Verification Pass

**Files:**
- Modify: none
- Test: `tests/market_data/test_kline_source_policy.py`
- Test: `tests/market_data/test_cn_akshare_provider.py`
- Test: `tests/market_data/test_kline_service.py`
- Test: `tests/market_data/test_registry.py`
- Test: `tests/test_market_routes.py`

- [ ] **Step 1: Run the focused AkShare migration suite**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data\\test_kline_source_policy.py .\\tests\\market_data\\test_cn_akshare_provider.py .\\tests\\market_data\\test_kline_service.py .\\tests\\market_data\\test_registry.py .\\tests\\test_market_routes.py -v`  
Expected: PASS with all AkShare migration tests green and no Tushare-only assertions remaining.

- [ ] **Step 2: Run the broader market-data regression suite**

Run: `.\\.venv\\Scripts\\python.exe -m pytest .\\tests\\market_data .\\tests\\test_market_routes.py -v`  
Expected: PASS

- [ ] **Step 3: Sanity-check the final diff before handoff**

Run: `git diff --stat -- pyproject.toml .env.example README.md README.zh-CN.md src/market_data tests`  
Expected: only market-data, tests, docs, and dependency files changed; no unrelated frontend or agent modules touched.

- [ ] **Step 4: Create the final integration commit**

```bash
git add pyproject.toml .env.example README.md README.zh-CN.md src/market_data tests
git commit -m "feat: migrate cn kline data source to akshare"
```

- [ ] **Step 5: Record the manual smoke-test follow-up**

```text
Manual follow-up after the test suite:
1. Start the backend.
2. Call /market/kline with:
   - interval=1d
   - interval=1w
   - interval=1M
   - interval=5m
3. Confirm the JSON `source` is always `cn_akshare`.
4. Confirm no request path asks for `TUSHARE_TOKEN`.
```
