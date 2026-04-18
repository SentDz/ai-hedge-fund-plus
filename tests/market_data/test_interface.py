import pytest

from src.data.models import Price
from src.market_data import interface


class _FailingProvider:
    def get_prices(self, *_args, **_kwargs):
        raise RuntimeError("provider unavailable")


class _FallbackProvider:
    def get_prices(self, *_args, **_kwargs):
        return [Price(open=1, close=2, high=3, low=1, volume=10, time="2024-01-02")]


def test_get_prices_for_symbol_falls_back_when_primary_provider_errors(monkeypatch):
    monkeypatch.setattr(interface, "get_provider_chain", lambda *_args, **_kwargs: ["primary", "fallback"])
    monkeypatch.setattr(
        interface,
        "get_provider",
        lambda name: _FailingProvider() if name == "primary" else _FallbackProvider(),
    )

    prices = interface.get_prices_for_symbol("300750", "2024-01-01", "2024-01-31")

    assert len(prices) == 1
    assert prices[0].close == 2


def test_get_prices_for_symbol_with_source_returns_successful_provider(monkeypatch):
    monkeypatch.setattr(interface, "get_provider_chain", lambda *_args, **_kwargs: ["primary", "fallback"])
    monkeypatch.setattr(
        interface,
        "get_provider",
        lambda name: _FailingProvider() if name == "primary" else _FallbackProvider(),
    )

    prices, source = interface.get_prices_for_symbol_with_source("300750", "2024-01-01", "2024-01-31")

    assert len(prices) == 1
    assert prices[0].close == 2
    assert source == "fallback"


def test_get_prices_for_symbol_with_source_raises_when_strict_source_fails(monkeypatch):
    monkeypatch.setattr(interface, "get_provider_chain", lambda *_args, **_kwargs: ["primary", "fallback"])
    monkeypatch.setattr(
        interface,
        "get_provider",
        lambda name: _FailingProvider() if name == "primary" else _FallbackProvider(),
    )

    with pytest.raises(RuntimeError, match="Approved K-line source"):
        interface.get_prices_for_symbol_with_source(
            "300750",
            "2024-01-01",
            "2024-01-31",
            provider_names=["primary"],
            strict_source=True,
        )
