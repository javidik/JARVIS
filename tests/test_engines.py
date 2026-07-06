from datetime import UTC, datetime, timedelta
from decimal import Decimal

from its.application.engines import (
    FVGEngine,
    LiquidityEngine,
    MarketStructureEngine,
    RiskConfig,
    RiskEngine,
    ScoreEngine,
)
from its.domain.models import Candle, MarketContext, Side, Trend


def candles() -> tuple[Candle, ...]:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    rows = []
    prices = [100, 101, 102, 103, 102, 104, 105, 106, 104, 108]
    for i, price in enumerate(prices):
        rows.append(
            Candle(
                "BTCUSDT",
                "15m",
                start + timedelta(minutes=15 * i),
                Decimal(price),
                Decimal(price + 2),
                Decimal(price - 2),
                Decimal(price + 1),
                Decimal(100 + i),
            )
        )
    return tuple(rows)


def test_score_threshold():
    engine = ScoreEngine({"trend": 20, "sweep": 20}, 40)
    result = engine.score({"trend": True, "sweep": True})
    assert result.passed
    assert result.total == 40


def test_risk_engine_position_size():
    plan = RiskEngine(RiskConfig()).plan(Side.LONG, Decimal("100"), Decimal("95"), Decimal("4"))
    assert plan.stop_loss == Decimal("94.00")
    assert plan.risk_reward == Decimal("2")
    assert plan.position_size > 0


def test_structure_engine_detects_trend():
    state = MarketStructureEngine().analyze(MarketContext("BTCUSDT", "15m", candles()))
    assert state.trend == Trend.BULLISH


def test_liquidity_engine_returns_state():
    state = LiquidityEngine().analyze(MarketContext("BTCUSDT", "15m", candles()))
    assert state.previous_day_high is not None


def test_fvg_engine_returns_state():
    state = FVGEngine().analyze(MarketContext("BTCUSDT", "15m", candles()))
    assert isinstance(state.bullish, bool)
