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
