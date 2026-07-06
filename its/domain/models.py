"""Domain models for market analysis, signals, risk, and orders."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID, uuid4


class Side(StrEnum):
    LONG = "LONG"
    SHORT = "SHORT"


class Trend(StrEnum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    RANGING = "RANGING"


class SignalStatus(StrEnum):
    PENDING_CONFIRMATION = "PENDING_CONFIRMATION"
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    EXPIRED = "EXPIRED"


@dataclass(frozen=True, slots=True)
class Candle:
    symbol: str
    timeframe: str
    opened_at: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


@dataclass(frozen=True, slots=True)
class MarketContext:
    symbol: str
    timeframe: str
    candles: tuple[Candle, ...]


@dataclass(frozen=True, slots=True)
class StructureState:
    trend: Trend
    swing_high: Decimal | None
    swing_low: Decimal | None
    bos: bool
    choch: bool
    higher_high: bool = False
    higher_low: bool = False
    lower_high: bool = False
    lower_low: bool = False


@dataclass(frozen=True, slots=True)
class LiquidityState:
    equal_high: bool
    equal_low: bool
    previous_day_high: Decimal | None
    previous_day_low: Decimal | None
    previous_week_high: Decimal | None
    previous_week_low: Decimal | None
    swept: bool


@dataclass(frozen=True, slots=True)
class FVGState:
    bullish: bool
    bearish: bool
    lower_bound: Decimal | None
    upper_bound: Decimal | None
    retested: bool
    mitigated: bool


@dataclass(frozen=True, slots=True)
class FilterResult:
    name: str
    passed: bool
    points: int
    details: str = ""


@dataclass(frozen=True, slots=True)
class ScoreResult:
    total: int
    threshold: int
    filters: tuple[FilterResult, ...]

    @property
    def passed(self) -> bool:
        return self.total >= self.threshold


@dataclass(frozen=True, slots=True)
class RiskPlan:
    entry: Decimal
    stop_loss: Decimal
    take_profit_1: Decimal
    take_profit_2: Decimal
    risk_percent: Decimal
    position_size: Decimal
    risk_reward: Decimal


@dataclass(slots=True)
class Signal:
    symbol: str
    timeframe: str
    side: Side
    score: ScoreResult
    risk: RiskPlan
    id: UUID = field(default_factory=uuid4)
    status: SignalStatus = SignalStatus.PENDING_CONFIRMATION
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
