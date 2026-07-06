"""Strategy orchestration for Liquidity Sweep -> MSS/BOS -> FVG retest."""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal

from its.application.engines import (
    FVGEngine,
    LiquidityEngine,
    MarketStructureEngine,
    RiskEngine,
    ScoreEngine,
)
from its.domain.models import MarketContext, Side, Signal, Trend


class BaseStrategy(ABC):
    @abstractmethod
    def evaluate(self, context: MarketContext) -> Signal | None: ...


class InstitutionalStrategy(BaseStrategy):
    def __init__(
        self,
        structure: MarketStructureEngine,
        liquidity: LiquidityEngine,
        fvg: FVGEngine,
        score: ScoreEngine,
        risk: RiskEngine,
    ) -> None:
        self.structure = structure
        self.liquidity = liquidity
        self.fvg = fvg
        self.score = score
        self.risk = risk

    def evaluate(self, context: MarketContext) -> Signal | None:
        if not context.candles:
            return None
        structure = self.structure.analyze(context)
        liquidity = self.liquidity.analyze(context)
        fvg = self.fvg.analyze(context)
        side = Side.LONG if structure.trend == Trend.BULLISH else Side.SHORT
        entry = context.candles[-1].close
        swing = structure.swing_low if side == Side.LONG else structure.swing_high
        if swing is None:
            return None
        atr = self._atr(context)
        risk = self.risk.plan(side, entry, swing, atr)
        checks = {
            "trend": structure.trend != Trend.RANGING,
            "sweep": liquidity.swept,
            "bos": structure.bos,
            "fvg": (fvg.bullish if side == Side.LONG else fvg.bearish) and fvg.retested,
            "volume": context.candles[-1].volume > self._average_volume(context),
            "atr": atr > 0,
            "rr": risk.risk_reward >= self.risk.config.min_risk_reward,
            "session": True,
        }
        score = self.score.score(checks)
        if not score.passed:
            return None
        return Signal(context.symbol, context.timeframe, side, score, risk)

    @staticmethod
    def _average_volume(context: MarketContext) -> Decimal:
        sample = context.candles[-20:]
        return sum((c.volume for c in sample), Decimal("0")) / Decimal(len(sample))

    @staticmethod
    def _atr(context: MarketContext) -> Decimal:
        sample = context.candles[-14:]
        if not sample:
            return Decimal("0")
        return sum((c.high - c.low for c in sample), Decimal("0")) / Decimal(len(sample))
