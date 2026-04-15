from __future__ import annotations

import re

CN_SYMBOL_PATTERN = re.compile(r"^(?P<code>\d{6})(?:\.(?P<suffix>SH|SZ|BJ|SS))?$")


def is_cn_symbol(symbol: str) -> bool:
    return bool(CN_SYMBOL_PATTERN.match(symbol.strip().upper()))


def normalize_symbol(raw: str) -> str:
    symbol = raw.strip().upper()
    match = CN_SYMBOL_PATTERN.match(symbol)
    if not match:
        return symbol

    code = match.group("code")
    suffix = match.group("suffix")

    if suffix:
        return f"{code}.{'SH' if suffix == 'SS' else suffix}"

    market = "SH" if code.startswith(("5", "6", "9")) else "SZ"
    return f"{code}.{market}"
