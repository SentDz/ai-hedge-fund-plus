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
