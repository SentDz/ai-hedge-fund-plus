from __future__ import annotations

from datetime import datetime, timedelta
from functools import lru_cache


@lru_cache(maxsize=1024)
def is_cn_trading_day(day: str) -> bool:
    date_value = datetime.strptime(day, "%Y-%m-%d")
    return date_value.weekday() < 5


def get_previous_cn_trading_day(day: str) -> str:
    current = datetime.strptime(day, "%Y-%m-%d")
    while True:
        current -= timedelta(days=1)
        candidate = current.strftime("%Y-%m-%d")
        if is_cn_trading_day(candidate):
            return candidate
