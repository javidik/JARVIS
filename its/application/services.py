"""Application use cases for scanning, confirmation, and execution."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

try:
    import structlog
except ModuleNotFoundError:  # pragma: no cover - dependency is installed in packaged runtime
    import logging

    class _KeywordLogger:
        def __init__(self, name: str) -> None:
            self._logger = logging.getLogger(name)

        def info(self, event: str, **kwargs: object) -> None:
            self._logger.info("%s %s", event, kwargs)

        def warning(self, event: str, **kwargs: object) -> None:
            self._logger.warning("%s %s", event, kwargs)

        def error(self, event: str, **kwargs: object) -> None:
            self._logger.error("%s %s", event, kwargs)

    class _StructlogFallback:
        @staticmethod
        def get_logger(name: str) -> _KeywordLogger:
            return _KeywordLogger(name)

    structlog = _StructlogFallback()

from its.application.strategy import BaseStrategy
from its.domain.models import MarketContext, SignalStatus
from its.domain.ports import Exchange, MarketDataSource, SignalRepository, TelegramGateway

log = structlog.get_logger(__name__)


class TradingService:
    def __init__(
        self,
        exchange: Exchange,
        market_data: MarketDataSource,
        strategy: BaseStrategy,
        repo: SignalRepository,
        telegram: TelegramGateway,
    ) -> None:
        self.exchange = exchange
        self.market_data = market_data
        self.strategy = strategy
        self.repo = repo
        self.telegram = telegram

    async def scan_symbol(self, symbol: str, timeframe: str, limit: int = 200) -> None:
        candles = await self.market_data.fetch_ohlcv(symbol, timeframe, limit)
        signal = self.strategy.evaluate(MarketContext(symbol, timeframe, candles))
        if signal is None:
            log.info("no_signal", symbol=symbol, timeframe=timeframe)
            return
        await self.repo.save_signal(signal)
        await self.telegram.send_signal(signal)
        log.info("signal_sent", signal_id=str(signal.id), score=signal.score.total)

    async def confirm_and_execute(
        self, signal_id: UUID, max_price_drift: Decimal = Decimal("0.002")
    ) -> bool:
        signal = await self.repo.get_signal(signal_id)
        if signal is None:
            return False
        candles = await self.market_data.fetch_ohlcv(signal.symbol, signal.timeframe, 200)
        fresh = self.strategy.evaluate(MarketContext(signal.symbol, signal.timeframe, candles))
        if fresh is None:
            signal.status = SignalStatus.REJECTED
            await self.repo.save_signal(signal)
            return False
        price_drift = abs(fresh.risk.entry - signal.risk.entry) / signal.risk.entry
        stop_increase = abs(fresh.risk.stop_loss - signal.risk.stop_loss) / signal.risk.stop_loss
        if (
            price_drift > max_price_drift
            or fresh.score.total < signal.score.threshold
            or fresh.side != signal.side
            or stop_increase > Decimal("0.10")
        ):
            signal.status = SignalStatus.REJECTED
            await self.repo.save_signal(signal)
            return False
        order_id = await self.exchange.create_order(
            signal.symbol, signal.side.value, signal.risk.position_size, None
        )
        await self.exchange.place_protection(
            signal.symbol, order_id, signal.risk.stop_loss, signal.risk.take_profit_1
        )
        signal.status = SignalStatus.EXECUTED
        await self.repo.save_signal(signal)
        return True
