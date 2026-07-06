"""Market structure, liquidity, fair-value-gap, scoring, and risk engines."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from its.domain.models import (
    FilterResult,
    FVGState,
    LiquidityState,
    MarketContext,
    RiskPlan,
    ScoreResult,
    Side,
    StructureState,
    Trend,
)


@dataclass(frozen=True, slots=True)
class RiskConfig:
    account_equity: Decimal = Decimal("10000")
    risk_percent: Decimal = Decimal("0.5")
    min_risk_reward: Decimal = Decimal("2.0")
    max_daily_loss_percent: Decimal = Decimal("2.0")
    max_open_positions: int = 2
    max_daily_trades: int = 3


class MarketStructureEngine:
    """Detects swings, trend, BOS, and CHoCH from candle closes."""

    def analyze(self, context: MarketContext) -> StructureState:
        candles = context.candles
        if len(candles) < 5:
            return StructureState(Trend.RANGING, None, None, False, False)
        highs = [c.high for c in candles[-5:]]
        lows = [c.low for c in candles[-5:]]
        closes = [c.close for c in candles[-3:]]
        higher_high = highs[-1] > max(highs[:-1])
        lower_low = lows[-1] < min(lows[:-1])
        higher_low = lows[-1] > lows[-2]
        lower_high = highs[-1] < highs[-2]
        trend = (
            Trend.BULLISH
            if closes[-1] > closes[0]
            else Trend.BEARISH if closes[-1] < closes[0] else Trend.RANGING
        )
        bos = (
            higher_high
            if trend == Trend.BULLISH
            else lower_low if trend == Trend.BEARISH else False
        )
        choch = (trend == Trend.BULLISH and lower_low) or (trend == Trend.BEARISH and higher_high)
        return StructureState(
            trend, max(highs), min(lows), bos, choch, higher_high, higher_low, lower_high, lower_low
        )


class LiquidityEngine:
    """Detects resting liquidity and recent sweeps."""

    def analyze(
        self, context: MarketContext, tolerance: Decimal = Decimal("0.001")
    ) -> LiquidityState:
        candles = context.candles
        if len(candles) < 10:
            return LiquidityState(False, False, None, None, None, None, False)
        highs = [c.high for c in candles]
        lows = [c.low for c in candles]
        prev_high = max(highs[:-1])
        prev_low = min(lows[:-1])
        last = candles[-1]
        equal_high = abs(highs[-2] - highs[-3]) / highs[-3] <= tolerance
        equal_low = abs(lows[-2] - lows[-3]) / lows[-3] <= tolerance
        swept_high = last.high > prev_high and last.close < prev_high
        swept_low = last.low < prev_low and last.close > prev_low
        return LiquidityState(
            equal_high, equal_low, prev_high, prev_low, prev_high, prev_low, swept_high or swept_low
        )


class FVGEngine:
    """Detects three-candle fair value gaps and retests."""

    def analyze(self, context: MarketContext) -> FVGState:
        candles = context.candles
        if len(candles) < 4:
            return FVGState(False, False, None, None, False, False)
        first, _, third = candles[-4], candles[-3], candles[-2]
        last = candles[-1]
        bullish = first.high < third.low
        bearish = first.low > third.high
        lower = first.high if bullish else third.high if bearish else None
        upper = third.low if bullish else first.low if bearish else None
        retested = (
            lower is not None and upper is not None and last.low <= upper and last.high >= lower
        )
        mitigated = retested and lower <= last.close <= upper
        return FVGState(bullish, bearish, lower, upper, retested, mitigated)


class ScoreEngine:
    def __init__(self, weights: dict[str, int], threshold: int) -> None:
        self.weights = weights
        self.threshold = threshold

    def score(self, checks: dict[str, bool]) -> ScoreResult:
        filters = tuple(
            FilterResult(name, checks.get(name, False), points if checks.get(name, False) else 0)
            for name, points in self.weights.items()
        )
        return ScoreResult(sum(item.points for item in filters), self.threshold, filters)


class RiskEngine:
    def __init__(self, config: RiskConfig) -> None:
        self.config = config

    def plan(self, side: Side, entry: Decimal, swing: Decimal, atr: Decimal) -> RiskPlan:
        buffer = atr * Decimal("0.25")
        stop = swing - buffer if side == Side.LONG else swing + buffer
        risk_per_unit = abs(entry - stop)
        if risk_per_unit <= 0:
            raise ValueError("risk per unit must be positive")
        risk_amount = self.config.account_equity * self.config.risk_percent / Decimal("100")
        size = risk_amount / risk_per_unit
        tp1 = (
            entry + risk_per_unit * Decimal("2")
            if side == Side.LONG
            else entry - risk_per_unit * Decimal("2")
        )
        tp2 = (
            entry + risk_per_unit * Decimal("3")
            if side == Side.LONG
            else entry - risk_per_unit * Decimal("3")
        )
        rr = abs(tp1 - entry) / risk_per_unit
        return RiskPlan(entry, stop, tp1, tp2, self.config.risk_percent, size, rr)
