from __future__ import annotations

from contextlib import contextmanager
import os
import re
from types import SimpleNamespace
from typing import Any

import pandas as pd
import requests

from src.data.models import CompanyNews, FinancialMetrics, InsiderTrade, Price
from src.market_data.providers.base import BaseMarketDataProvider
from src.market_data.symbols import normalize_symbol

try:
    import akshare as ak  # type: ignore
except ImportError:

    def _missing_dependency(*_args, **_kwargs):
        raise RuntimeError("akshare is required for CNAkshareProvider")

    ak = SimpleNamespace(
        stock_zh_a_hist=_missing_dependency,
        stock_zh_a_hist_min_em=_missing_dependency,
        stock_zh_a_spot_em=_missing_dependency,
    )

DAY_INTERVAL_MAP = {"1d": "daily", "1w": "weekly", "1M": "monthly"}
MINUTE_INTERVAL_MAP = {"1m": "1", "5m": "5", "15m": "15", "30m": "30", "60m": "60"}
_CN_NUMBER_UNITS = {"万": 10_000, "亿": 100_000_000}
AKSHARE_DIRECT_HOSTS = [
    "eastmoney.com",
    ".eastmoney.com",
    "push2his.eastmoney.com",
    "push2.eastmoney.com",
    "finance.eastmoney.com",
    "data.eastmoney.com",
    "datacenter-web.eastmoney.com",
    "10jqka.com.cn",
    ".10jqka.com.cn",
    "basic.10jqka.com.cn",
]


def _normalize_adjust(adjust: str | None) -> str:
    return adjust or ""


def _normalize_boundary(value: str, *, end_of_day: bool) -> str:
    if " " in value:
        return value
    suffix = "23:59:59" if end_of_day else "00:00:00"
    return f"{value} {suffix}"


def _find_first_column(dataframe: pd.DataFrame, candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in dataframe.columns:
            return candidate
    return None


def _to_timestamp(value: str | None, *, end_of_day: bool = False) -> pd.Timestamp | None:
    if value is None:
        return None
    timestamp = pd.to_datetime(_normalize_boundary(value, end_of_day=end_of_day), errors="coerce")
    if pd.isna(timestamp):
        return None
    return timestamp


def _to_ratio(value: Any) -> float | None:
    number = _safe_number(value)
    if number is None:
        return None
    return number / 100


def _parse_cn_number(value: Any) -> float | None:
    if value is None:
        return None

    text = str(value).strip().replace(",", "")
    if not text or text in {"--", "未披露", "nan", "None", "<NA>"}:
        return None

    sign = 1.0
    for prefix, prefix_sign in (("增持", 1.0), ("减持", -1.0), ("买入", 1.0), ("卖出", -1.0)):
        if text.startswith(prefix):
            sign = prefix_sign
            text = text[len(prefix) :].strip()
            break

    match = re.match(r"^([+-]?\d+(?:\.\d+)?)([万亿]?)$", text)
    if match is None:
        return _safe_number(text)

    magnitude = float(match.group(1))
    unit = match.group(2)
    return sign * magnitude * _CN_NUMBER_UNITS.get(unit, 1)


@contextmanager
def bypass_system_proxy_for_akshare():
    previous_no_proxy = os.environ.get("NO_PROXY")
    previous_no_proxy_lower = os.environ.get("no_proxy")

    merged_hosts: list[str] = []
    for value in (previous_no_proxy, previous_no_proxy_lower):
        if not value:
            continue
        for host in value.split(","):
            host = host.strip()
            if host and host not in merged_hosts:
                merged_hosts.append(host)
    for host in AKSHARE_DIRECT_HOSTS:
        if host not in merged_hosts:
            merged_hosts.append(host)

    merged_value = ",".join(merged_hosts)
    os.environ["NO_PROXY"] = merged_value
    os.environ["no_proxy"] = merged_value
    try:
        yield
    finally:
        if previous_no_proxy is None:
            os.environ.pop("NO_PROXY", None)
        else:
            os.environ["NO_PROXY"] = previous_no_proxy

        if previous_no_proxy_lower is None:
            os.environ.pop("no_proxy", None)
        else:
            os.environ["no_proxy"] = previous_no_proxy_lower


class CNAkshareProvider(BaseMarketDataProvider):
    @property
    def name(self) -> str:
        return "cn_akshare"

    @staticmethod
    def _normalize_code(symbol: str) -> str:
        return normalize_symbol(symbol).split(".")[0]

    @staticmethod
    def _to_sina_symbol(symbol: str) -> str:
        normalized = normalize_symbol(symbol)
        code, market = normalized.split(".")
        prefix = "sh" if market == "SH" else "sz"
        return f"{prefix}{code}"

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
            "鏃ユ湡": "time",
            "鏃堕棿": "time",
            "\u5f00\u76d8": "open",
            "open": "open",
            "Open": "open",
            "寮€鐩?:": "open",
            "寮€鐩?": "open",
            "\u6536\u76d8": "close",
            "close": "close",
            "Close": "close",
            "鏀剁洏": "close",
            "\u6700\u9ad8": "high",
            "high": "high",
            "High": "high",
            "鏈€楂?:": "high",
            "鏈€楂?": "high",
            "\u6700\u4f4e": "low",
            "low": "low",
            "Low": "low",
            "鏈€浣?:": "low",
            "鏈€浣?": "low",
            "\u6210\u4ea4\u91cf": "volume",
            "volume": "volume",
            "Volume": "volume",
            "鎴愪氦閲?:": "volume",
            "鎴愪氦閲?": "volume",
        }
        frame = dataframe.rename(columns=column_map).copy()
        required_columns = ["time", "open", "close", "high", "low", "volume"]
        missing_columns = [column for column in required_columns if column not in frame.columns]
        if missing_columns:
            raise ValueError(f"AkShare price dataframe missing columns: {missing_columns}")

        frame = frame[required_columns]
        frame["time"] = pd.to_datetime(frame["time"], errors="coerce")
        for column in ("open", "close", "high", "low", "volume"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = frame.dropna(subset=required_columns).sort_values("time").reset_index(drop=True)
        return frame

    def _get_company_info(self, symbol: str) -> dict[str, Any]:
        try:
            with bypass_system_proxy_for_akshare():
                dataframe = ak.stock_individual_info_em(symbol=self._normalize_code(symbol))
        except Exception:
            return {}
        if dataframe is None or dataframe.empty:
            return {}

        item_column = _find_first_column(dataframe, ["item", "项目"])
        value_column = _find_first_column(dataframe, ["value", "值"])
        if item_column is None or value_column is None:
            return {}

        info: dict[str, Any] = {}
        for row_data in dataframe.to_dict("records"):
            item = row_data.get(item_column)
            value = row_data.get(value_column)
            if item is None:
                continue
            info[str(item).strip()] = value
        return info

    def _normalize_sina_daily_frame(
        self,
        dataframe: pd.DataFrame,
        start_date: str,
        end_date: str,
        interval: str,
    ) -> pd.DataFrame:
        if dataframe is None or dataframe.empty:
            return pd.DataFrame()

        frame = dataframe.rename(
            columns={
                "date": "time",
                "open": "open",
                "high": "high",
                "low": "low",
                "close": "close",
                "volume": "volume",
            }
        ).copy()
        required_columns = ["time", "open", "high", "low", "close", "volume"]
        if any(column not in frame.columns for column in required_columns):
            raise ValueError("Sina daily dataframe missing required columns")

        frame["time"] = pd.to_datetime(frame["time"], errors="coerce")
        for column in ("open", "high", "low", "close", "volume"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = frame.dropna(subset=required_columns).sort_values("time")

        start_boundary = _to_timestamp(start_date, end_of_day=False)
        end_boundary = _to_timestamp(end_date, end_of_day=True)
        if start_boundary is not None:
            frame = frame[frame["time"] >= start_boundary]
        if end_boundary is not None:
            frame = frame[frame["time"] <= end_boundary]
        if frame.empty:
            return pd.DataFrame(columns=required_columns)

        if interval == "1d":
            frame["time"] = frame["time"].dt.strftime("%Y-%m-%d")
            return frame[required_columns].reset_index(drop=True)

        rule = {"1w": "W-FRI", "1M": "ME"}[interval]
        grouped = frame.groupby(pd.Grouper(key="time", freq=rule))
        aggregated = grouped.agg(
            {
                "time": "last",
                "open": "first",
                "high": "max",
                "low": "min",
                "close": "last",
                "volume": "sum",
            }
        ).dropna(subset=["time", "open", "high", "low", "close"]).reset_index(drop=True)
        aggregated["time"] = pd.to_datetime(aggregated["time"], errors="coerce").dt.strftime("%Y-%m-%d")
        return aggregated[required_columns].reset_index(drop=True)

    def _normalize_sina_minute_frame(
        self,
        dataframe: pd.DataFrame,
        start_date: str,
        end_date: str,
    ) -> pd.DataFrame:
        if dataframe is None or dataframe.empty:
            return pd.DataFrame()

        frame = dataframe.rename(
            columns={
                "day": "time",
                "open": "open",
                "high": "high",
                "low": "low",
                "close": "close",
                "volume": "volume",
            }
        ).copy()
        required_columns = ["time", "open", "high", "low", "close", "volume"]
        if any(column not in frame.columns for column in required_columns):
            raise ValueError("Sina minute dataframe missing required columns")

        frame["time"] = pd.to_datetime(frame["time"], errors="coerce")
        for column in ("open", "high", "low", "close", "volume"):
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = frame.dropna(subset=required_columns).sort_values("time")

        start_boundary = _to_timestamp(start_date, end_of_day=False)
        end_boundary = _to_timestamp(end_date, end_of_day=True)
        if start_boundary is not None:
            frame = frame[frame["time"] >= start_boundary]
        if end_boundary is not None:
            frame = frame[frame["time"] <= end_boundary]

        frame["time"] = frame["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
        return frame[required_columns].reset_index(drop=True)

    def _get_prices_from_sina(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str,
        adjust: str | None = None,
    ) -> pd.DataFrame:
        sina_symbol = self._to_sina_symbol(symbol)
        with bypass_system_proxy_for_akshare():
            if interval in DAY_INTERVAL_MAP:
                dataframe = ak.stock_zh_a_daily(
                    symbol=sina_symbol,
                    start_date=start_date.replace("-", ""),
                    end_date=end_date.replace("-", ""),
                    adjust=_normalize_adjust(adjust),
                )
                return self._normalize_sina_daily_frame(dataframe, start_date, end_date, interval)

            if interval in MINUTE_INTERVAL_MAP:
                dataframe = ak.stock_zh_a_minute(
                    symbol=sina_symbol,
                    period=MINUTE_INTERVAL_MAP[interval],
                    adjust=_normalize_adjust(adjust),
                )
                return self._normalize_sina_minute_frame(dataframe, start_date, end_date)

        raise ValueError(f"Unsupported interval for provider: {interval}")

    def get_prices(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        interval: str = "1d",
        adjust: str | None = None,
    ) -> list[Price]:
        normalized_symbol = self._normalize_code(symbol)

        with bypass_system_proxy_for_akshare():
            try:
                if interval in DAY_INTERVAL_MAP:
                    dataframe = ak.stock_zh_a_hist(
                        symbol=normalized_symbol,
                        period=DAY_INTERVAL_MAP[interval],
                        start_date=start_date.replace("-", ""),
                        end_date=end_date.replace("-", ""),
                        adjust=_normalize_adjust(adjust),
                    )
                    frame = self._normalize_frame(dataframe)
                    frame["time"] = frame["time"].dt.strftime("%Y-%m-%d")
                elif interval in MINUTE_INTERVAL_MAP:
                    dataframe = ak.stock_zh_a_hist_min_em(
                        symbol=normalized_symbol,
                        start_date=_normalize_boundary(start_date, end_of_day=False),
                        end_date=_normalize_boundary(end_date, end_of_day=True),
                        period=MINUTE_INTERVAL_MAP[interval],
                        adjust=_normalize_adjust(adjust),
                    )
                    frame = self._normalize_frame(dataframe)
                    frame["time"] = frame["time"].dt.strftime("%Y-%m-%d %H:%M:%S")
                else:
                    raise ValueError(f"Unsupported interval for provider: {interval}")
            except Exception:
                frame = self._get_prices_from_sina(symbol, start_date, end_date, interval, adjust)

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

    def search_securities(self, query: str) -> list[dict[str, Any]]:
        try:
            with bypass_system_proxy_for_akshare():
                dataframe = ak.stock_zh_a_spot_em()
        except Exception:
            return []
        if dataframe is None or dataframe.empty:
            return []

        code_column = "浠ｇ爜" if "浠ｇ爜" in dataframe.columns else "symbol"
        name_column = "鍚嶇О" if "鍚嶇О" in dataframe.columns else "name"
        if code_column not in dataframe.columns or name_column not in dataframe.columns:
            return []

        normalized_query = query.strip().lower()
        filtered = dataframe[
            dataframe[code_column].astype(str).str.lower().str.contains(normalized_query)
            | dataframe[name_column].astype(str).str.lower().str.contains(normalized_query)
        ].head(20)

        items = []
        for _, row in filtered.iterrows():
            code = str(row.get(code_column))
            symbol = normalize_symbol(code)
            items.append(
                {
                    "symbol": symbol,
                    "name": str(row.get(name_column)),
                    "market": symbol.split(".")[-1],
                }
            )
        return items

    def get_realtime_quotes(self, symbols: list[str]) -> dict[str, dict[str, Any]]:
        try:
            with bypass_system_proxy_for_akshare():
                dataframe = ak.stock_zh_a_spot_em()
        except Exception:
            dataframe = pd.DataFrame()
        if dataframe is None or dataframe.empty:
            return self._get_realtime_quotes_from_sina(symbols)

        code_column = "浠ｇ爜" if "浠ｇ爜" in dataframe.columns else "symbol"
        price_column = "鏈€鏂颁环" if "鏈€鏂颁环" in dataframe.columns else "price"
        open_column = "浠婂紑" if "浠婂紑" in dataframe.columns else "open"
        high_column = "鏈€楂?" if "鏈€楂?" in dataframe.columns else "high"
        low_column = "鏈€浣?" if "鏈€浣?" in dataframe.columns else "low"
        prev_close_column = "鏄ㄦ敹" if "鏄ㄦ敹" in dataframe.columns else "previous_close"
        volume_column = "鎴愪氦閲?" if "鎴愪氦閲?" in dataframe.columns else "volume"

        if code_column not in dataframe.columns:
            return self._get_realtime_quotes_from_sina(symbols)

        wanted_codes = {self._normalize_code(symbol): normalize_symbol(symbol) for symbol in symbols}
        filtered = dataframe[dataframe[code_column].astype(str).isin(wanted_codes.keys())]

        result: dict[str, dict[str, Any]] = {}
        for _, row in filtered.iterrows():
            code = str(row.get(code_column))
            symbol = wanted_codes.get(code)
            if symbol is None:
                continue
            result[symbol] = {
                "symbol": symbol,
                "price": _safe_number(row.get(price_column)),
                "open": _safe_number(row.get(open_column)),
                "high": _safe_number(row.get(high_column)),
                "low": _safe_number(row.get(low_column)),
                "previous_close": _safe_number(row.get(prev_close_column)),
                "volume": _safe_number(row.get(volume_column)),
                "source": self.name,
            }
        return result or self._get_realtime_quotes_from_sina(symbols)

    def _get_realtime_quotes_from_sina(self, symbols: list[str]) -> dict[str, dict[str, Any]]:
        normalized_symbols = [normalize_symbol(symbol) for symbol in symbols]
        if not normalized_symbols:
            return {}

        sina_symbol_map = {
            self._to_sina_symbol(symbol): normalize_symbol(symbol) for symbol in normalized_symbols
        }
        with bypass_system_proxy_for_akshare():
            response = requests.get(
                "http://hq.sinajs.cn/list=" + ",".join(sina_symbol_map.keys()),
                headers={
                    "Referer": "https://finance.sina.com.cn",
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
                    ),
                },
                timeout=10,
            )

        response.encoding = "gbk"
        result: dict[str, dict[str, Any]] = {}
        for line in response.text.splitlines():
            line = line.strip()
            if not line.startswith("var hq_str_") or '="' not in line:
                continue

            prefix, payload = line.split('="', 1)
            payload = payload.removesuffix('";')
            sina_symbol = prefix.replace("var hq_str_", "", 1)
            normalized_symbol = sina_symbol_map.get(sina_symbol)
            if normalized_symbol is None or not payload:
                continue

            fields = payload.split(",")
            if len(fields) < 10 or not fields[0]:
                continue

            result[normalized_symbol] = {
                "symbol": normalized_symbol,
                "price": _safe_number(fields[3] if len(fields) > 3 else None),
                "open": _safe_number(fields[1] if len(fields) > 1 else None),
                "high": _safe_number(fields[4] if len(fields) > 4 else None),
                "low": _safe_number(fields[5] if len(fields) > 5 else None),
                "previous_close": _safe_number(fields[2] if len(fields) > 2 else None),
                "volume": _safe_number(fields[8] if len(fields) > 8 else None),
                "source": "cn_sina",
            }

        return result

    def get_financial_metrics(
        self,
        symbol: str,
        end_date: str,
        period: str = "ttm",
        limit: int = 10,
    ) -> list[FinancialMetrics]:
        normalized_symbol = normalize_symbol(symbol)
        try:
            with bypass_system_proxy_for_akshare():
                dataframe = ak.stock_financial_abstract_new_ths(symbol=self._normalize_code(symbol))
        except Exception:
            return []
        if dataframe is None or dataframe.empty:
            return []

        required_columns = {"report_date", "metric_name", "value"}
        if not required_columns.issubset(dataframe.columns):
            return []

        frame = dataframe[list(required_columns)].copy()
        frame["report_date"] = pd.to_datetime(frame["report_date"], errors="coerce")
        frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
        frame = frame.dropna(subset=["report_date", "metric_name"])

        end_boundary = _to_timestamp(end_date, end_of_day=True)
        if end_boundary is not None:
            frame = frame[frame["report_date"] <= end_boundary]
        if frame.empty:
            return []

        company_info = self._get_company_info(symbol)
        market_cap = _safe_number(company_info.get("总市值"))

        report_dates = (
            frame["report_date"]
            .drop_duplicates()
            .sort_values(ascending=False)
            .head(limit)
            .tolist()
        )

        metrics: list[FinancialMetrics] = []
        for report_date in report_dates:
            report_rows = frame[frame["report_date"] == report_date]
            metric_map = {
                str(row.metric_name): _safe_number(row.value)
                for row in report_rows.itertuples(index=False)
            }
            metrics.append(
                FinancialMetrics(
                    ticker=normalized_symbol,
                    report_period=report_date.strftime("%Y-%m-%d"),
                    period="report",
                    currency="CNY",
                    market_cap=market_cap,
                    enterprise_value=None,
                    price_to_earnings_ratio=None,
                    price_to_book_ratio=None,
                    price_to_sales_ratio=None,
                    enterprise_value_to_ebitda_ratio=None,
                    enterprise_value_to_revenue_ratio=None,
                    free_cash_flow_yield=None,
                    peg_ratio=None,
                    gross_margin=_to_ratio(metric_map.get("sale_gross_margin")),
                    operating_margin=None,
                    net_margin=_to_ratio(metric_map.get("sale_net_interest_ratio")),
                    return_on_equity=_to_ratio(
                        metric_map.get("index_weighted_avg_roe")
                        or metric_map.get("index_full_diluted_roe")
                    ),
                    return_on_assets=None,
                    return_on_invested_capital=None,
                    asset_turnover=None,
                    inventory_turnover=_safe_number(metric_map.get("inventory_turnover_ratio")),
                    receivables_turnover=None,
                    days_sales_outstanding=_safe_number(
                        metric_map.get("receive_accounts_turnover_days")
                    ),
                    operating_cycle=_safe_number(metric_map.get("business_cycle")),
                    working_capital_turnover=None,
                    current_ratio=_safe_number(metric_map.get("current_ratio")),
                    quick_ratio=_safe_number(metric_map.get("quick_ratio")),
                    cash_ratio=None,
                    operating_cash_flow_ratio=None,
                    debt_to_equity=_safe_number(metric_map.get("equity_ratio")),
                    debt_to_assets=_to_ratio(metric_map.get("assets_debt_ratio")),
                    interest_coverage=None,
                    revenue_growth=_to_ratio(
                        metric_map.get("calculate_operating_income_total_yoy_growth_ratio")
                    ),
                    earnings_growth=_to_ratio(
                        metric_map.get("calculate_parent_holder_net_profit_yoy_growth_ratio")
                    ),
                    book_value_growth=None,
                    earnings_per_share_growth=None,
                    free_cash_flow_growth=None,
                    operating_income_growth=_to_ratio(
                        metric_map.get("calculate_operating_income_total_yoy_growth_ratio")
                    ),
                    ebitda_growth=None,
                    payout_ratio=None,
                    earnings_per_share=_safe_number(metric_map.get("basic_eps")),
                    book_value_per_share=_safe_number(metric_map.get("calc_per_net_assets")),
                    free_cash_flow_per_share=None,
                )
            )
        return metrics

    def get_company_news(
        self,
        symbol: str,
        end_date: str,
        start_date: str | None = None,
        limit: int = 1000,
    ) -> list[CompanyNews]:
        normalized_symbol = normalize_symbol(symbol)
        try:
            with bypass_system_proxy_for_akshare():
                dataframe = ak.stock_news_em(symbol=self._normalize_code(symbol))
        except Exception:
            return []
        if dataframe is None or dataframe.empty:
            return []

        title_column = _find_first_column(dataframe, ["新闻标题"])
        date_column = _find_first_column(dataframe, ["发布时间"])
        source_column = _find_first_column(dataframe, ["文章来源"])
        url_column = _find_first_column(dataframe, ["新闻链接"])
        if None in {title_column, date_column, source_column, url_column}:
            return []

        frame = dataframe.copy()
        frame["date"] = pd.to_datetime(frame[date_column], errors="coerce")
        frame = frame.dropna(subset=["date"]).sort_values("date", ascending=False)

        start_boundary = _to_timestamp(start_date, end_of_day=False)
        end_boundary = _to_timestamp(end_date, end_of_day=True)
        if start_boundary is not None:
            frame = frame[frame["date"] >= start_boundary]
        if end_boundary is not None:
            frame = frame[frame["date"] <= end_boundary]
        if frame.empty:
            return []

        items: list[CompanyNews] = []
        for row_data in frame.head(limit).to_dict("records"):
            items.append(
                CompanyNews(
                    ticker=normalized_symbol,
                    title=str(row_data.get(title_column) or "").strip(),
                    author=None,
                    source=str(row_data.get(source_column) or "东方财富").strip() or "东方财富",
                    date=row_data["date"].strftime("%Y-%m-%d %H:%M:%S"),
                    url=str(row_data.get(url_column) or "").strip(),
                    sentiment=None,
                )
            )
        return [item for item in items if item.title and item.url]

    def get_insider_trades(
        self,
        symbol: str,
        end_date: str,
        start_date: str | None = None,
        limit: int = 1000,
    ) -> list[InsiderTrade]:
        normalized_symbol = normalize_symbol(symbol)
        try:
            with bypass_system_proxy_for_akshare():
                dataframe = ak.stock_management_change_ths(symbol=self._normalize_code(symbol))
        except Exception:
            return []
        if dataframe is None or dataframe.empty:
            return []

        date_column = _find_first_column(dataframe, ["变动日期"])
        name_column = _find_first_column(dataframe, ["变动人"])
        relationship_column = _find_first_column(dataframe, ["与公司高管关系"])
        shares_column = _find_first_column(dataframe, ["变动数量"])
        price_column = _find_first_column(dataframe, ["交易均价"])
        remaining_column = _find_first_column(dataframe, ["剩余股数"])
        route_column = _find_first_column(dataframe, ["股份变动途径"])
        if None in {
            date_column,
            name_column,
            relationship_column,
            shares_column,
            price_column,
            remaining_column,
            route_column,
        }:
            return []

        frame = dataframe.copy()
        frame["transaction_date"] = pd.to_datetime(frame[date_column], errors="coerce")
        frame = frame.dropna(subset=["transaction_date"]).sort_values(
            "transaction_date",
            ascending=False,
        )

        start_boundary = _to_timestamp(start_date, end_of_day=False)
        end_boundary = _to_timestamp(end_date, end_of_day=True)
        if start_boundary is not None:
            frame = frame[frame["transaction_date"] >= start_boundary]
        if end_boundary is not None:
            frame = frame[frame["transaction_date"] <= end_boundary]
        if frame.empty:
            return []

        company_info = self._get_company_info(symbol)
        issuer = str(company_info.get("股票简称") or "").strip() or None

        trades: list[InsiderTrade] = []
        for row_data in frame.head(limit).to_dict("records"):
            relationship = str(row_data.get(relationship_column) or "").strip() or None
            transaction_shares = _parse_cn_number(row_data.get(shares_column))
            transaction_price = _safe_number(row_data.get(price_column))
            transaction_value = (
                abs(transaction_shares) * transaction_price
                if transaction_shares is not None and transaction_price is not None
                else None
            )
            trades.append(
                InsiderTrade(
                    ticker=normalized_symbol,
                    issuer=issuer,
                    name=str(row_data.get(name_column) or "").strip() or None,
                    title=relationship,
                    is_board_director=bool(relationship and "董事" in relationship),
                    transaction_date=row_data["transaction_date"].strftime("%Y-%m-%d"),
                    transaction_shares=transaction_shares,
                    transaction_price_per_share=transaction_price,
                    transaction_value=transaction_value,
                    shares_owned_before_transaction=None,
                    shares_owned_after_transaction=_parse_cn_number(row_data.get(remaining_column)),
                    security_title=str(row_data.get(route_column) or "").strip() or None,
                    filing_date=row_data["transaction_date"].strftime("%Y-%m-%d"),
                )
            )
        return trades


def _safe_number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
