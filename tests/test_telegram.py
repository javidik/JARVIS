from decimal import Decimal

from its.domain.models import FilterResult, RiskPlan, ScoreResult, Side, Signal
from its.infrastructure.telegram.bot import TelegramBotGateway


def test_telegram_message_contains_buttons_context():
    signal = Signal(
        "BTCUSDT",
        "15m",
        Side.LONG,
        ScoreResult(94, 90, (FilterResult("trend", True, 20),)),
        RiskPlan(
            Decimal("100"),
            Decimal("95"),
            Decimal("110"),
            Decimal("115"),
            Decimal("0.5"),
            Decimal("1"),
            Decimal("2"),
        ),
    )
    msg = TelegramBotGateway._format(signal)
    assert "Institutional Score: 94" in msg
    assert "BTCUSDT" in msg
