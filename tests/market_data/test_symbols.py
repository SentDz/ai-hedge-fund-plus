from src.market_data.symbols import is_cn_symbol, normalize_symbol


def test_normalize_symbol_adds_cn_suffix():
    assert normalize_symbol("600519") == "600519.SH"
    assert normalize_symbol("000001") == "000001.SZ"


def test_is_cn_symbol_detects_supported_variants():
    assert is_cn_symbol("600519")
    assert is_cn_symbol("600519.SH")
    assert is_cn_symbol("600519.ss")
    assert is_cn_symbol("430001.BJ")
    assert not is_cn_symbol("AAPL")
