"""Dependency-injection factory for the ITS application graph."""

from __future__ import annotations

from dataclasses import dataclass

from its.application.engines import (
    FVGEngine,
    LiquidityEngine,
    MarketStructureEngine,
    RiskConfig,
    RiskEngine,
    ScoreEngine,
)
from its.application.services import TradingService
from its.application.strategy import InstitutionalStrategy
from its.config.settings import Settings
from its.domain.ports import Exchange, MarketDataSource, SignalRepository, TelegramGateway
from its.infrastructure.database.repositories import InMemorySignalRepository
from its.infrastructure.exchange.paper import PaperExchangeAdapter
from its.infrastructure.market_data.rest import RestMarketDataSource
from its.infrastructure.telegram.bot import TelegramBotGateway


@dataclass(frozen=True, slots=True)
class Container:
    settings: Settings
    exchange: Exchange
    market_data: MarketDataSource
    repository: SignalRepository
    telegram: TelegramGateway
    trading_service: TradingService


def build_container(settings: Settings | None = None) -> Container:
    """Build the dependency graph from configuration.

    Defaults remain safe: paper exchange and paper market data are used unless explicit
    exchange or market-data settings are provided.
    """

    resolved = settings or Settings()
    exchange = build_exchange(resolved)
    market_data = build_market_data_source(resolved, exchange)
    repository: SignalRepository = InMemorySignalRepository()
    telegram: TelegramGateway = TelegramBotGateway(
        resolved.telegram_token, resolved.telegram_chat_id
    )
    strategy = InstitutionalStrategy(
        MarketStructureEngine(),
        LiquidityEngine(),
        FVGEngine(),
        ScoreEngine(resolved.score_weights, resolved.score_threshold),
        RiskEngine(RiskConfig(account_equity=resolved.account_equity)),
    )
    trading_service = TradingService(exchange, market_data, strategy, repository, telegram)
    return Container(resolved, exchange, market_data, repository, telegram, trading_service)


def build_exchange(settings: Settings) -> Exchange:
    """Create the configured execution exchange adapter."""

    name = settings.exchange_name.lower()
    if name == "paper":
        return PaperExchangeAdapter()
    if name == "bybit":
        from its.infrastructure.exchange.ccxt_adapter import BybitAdapter

        return BybitAdapter(
            settings.exchange_api_key, settings.exchange_api_secret, settings.sandbox
        )
    if name == "binance":
        from its.infrastructure.exchange.ccxt_adapter import BinanceAdapter

        return BinanceAdapter(
            settings.exchange_api_key, settings.exchange_api_secret, settings.sandbox
        )
    if name == "okx":
        from its.infrastructure.exchange.ccxt_adapter import OKXAdapter

        return OKXAdapter(
            settings.exchange_api_key,
            settings.exchange_api_secret,
            settings.sandbox,
            password=settings.exchange_passphrase,
        )
    raise ValueError(f"unsupported exchange: {settings.exchange_name}")


def build_market_data_source(settings: Settings, exchange: Exchange) -> MarketDataSource:
    """Create the configured market-data source adapter."""

    name = settings.market_data_source.lower()
    if name in {"exchange", "paper"}:
        return exchange
    if name == "rest":
        if not settings.market_data_base_url:
            raise ValueError("market_data_base_url is required when market_data_source=rest")
        return RestMarketDataSource(
            settings.market_data_base_url,
            settings.market_data_api_key,
            settings.market_data_timeout_seconds,
        )
    raise ValueError(f"unsupported market data source: {settings.market_data_source}")
