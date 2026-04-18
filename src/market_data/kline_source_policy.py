from __future__ import annotations

import os

APPROVED_KLINE_SOURCES = {"cn_akshare"}


def get_kline_source_mode() -> str:
    return os.getenv("KLINE_SOURCE_MODE", "strict").strip().lower() or "strict"


def assert_kline_source_allowed(source_name: str | None) -> None:
    if source_name in APPROVED_KLINE_SOURCES:
        return
    raise ValueError(f"K-line source {source_name!r} is not approved for K-line rendering")
