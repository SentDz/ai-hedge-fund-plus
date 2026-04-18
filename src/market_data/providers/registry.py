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
    from src.market_data.providers.cn_tushare_provider import CNTushareProvider
    from src.market_data.providers.financial_datasets_provider import FinancialDatasetsProvider

    register_provider(CNTushareProvider())
    register_provider(CNAkshareProvider())
    register_provider(CNBaoStockProvider())
    register_provider(FinancialDatasetsProvider())
