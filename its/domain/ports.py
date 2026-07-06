"""Ports owned by the domain/application core."""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal
from uuid import UUID

from its.domain.models import Candle, Signal


class MarketDataSource(ABC):
    """Source of normalized OHLCV candles for strategy analysis."""

    @abstractmethod
    async def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> tuple[Candle, ...]: ...


class Exchange(MarketDataSource, ABC):
    """Trading venue capable of market data and order execution."""

    @abstractmethod
    async def create_order(
        self, symbol: str, side: str, quantity: Decimal, entry: Decimal | None = None
    ) -> str: ...

    @abstractmethod
    async def place_protection(
        self, symbol: str, order_id: str, stop_loss: Decimal, take_profit: Decimal
    ) -> None: ...


class SignalRepository(ABC):
    @abstractmethod
    async def save_signal(self, signal: Signal) -> None: ...

    @abstractmethod
    async def get_signal(self, signal_id: UUID) -> Signal | None: ...


class TelegramGateway(ABC):
    @abstractmethod
    async def send_signal(self, signal: Signal) -> None: ...
