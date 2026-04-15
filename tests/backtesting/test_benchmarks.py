from src.backtesting.benchmarks import get_default_benchmark_ticker


def test_cn_universe_defaults_to_hs300():
    assert get_default_benchmark_ticker(["600519.SH", "000001.SZ"]) == "000300.SH"


def test_mixed_or_non_cn_universe_defaults_to_spy():
    assert get_default_benchmark_ticker(["AAPL"]) == "SPY"
    assert get_default_benchmark_ticker(["600519.SH", "AAPL"]) == "SPY"
