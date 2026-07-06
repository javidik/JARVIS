"""Telegram notification gateway."""

from __future__ import annotations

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

try:
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.ext import Application
except ModuleNotFoundError:  # pragma: no cover - allows domain tests without optional runtime deps
    InlineKeyboardButton = None  # type: ignore[assignment]
    InlineKeyboardMarkup = None  # type: ignore[assignment]
    Application = None  # type: ignore[assignment]

from its.domain.models import Signal
from its.domain.ports import TelegramGateway

log = structlog.get_logger(__name__)


class TelegramBotGateway(TelegramGateway):
    def __init__(self, token: str, chat_id: str) -> None:
        self.chat_id = chat_id
        self.enabled = bool(token and chat_id)
        self.app = (
            Application.builder().token(token).build()
            if self.enabled and Application is not None
            else None
        )

    async def send_signal(self, signal: Signal) -> None:
        message = self._format(signal)
        if (
            not self.enabled
            or self.app is None
            or InlineKeyboardButton is None
            or InlineKeyboardMarkup is None
        ):
            log.info("telegram_disabled", message=message)
            return
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("OPEN", callback_data=f"open:{signal.id}"),
                    InlineKeyboardButton("SKIP", callback_data=f"skip:{signal.id}"),
                    InlineKeyboardButton("LATER", callback_data=f"later:{signal.id}"),
                ]
            ]
        )
        await self.app.bot.send_message(chat_id=self.chat_id, text=message, reply_markup=keyboard)

    @staticmethod
    def _format(signal: Signal) -> str:
        passed = {f.name: "✅" if f.passed else "❌" for f in signal.score.filters}
        lines = [
            signal.symbol,
            signal.side.value,
            f"Institutional Score: {signal.score.total}",
            f"Trend {passed.get('trend', '❌')}",
            f"Sweep {passed.get('sweep', '❌')}",
            f"BOS {passed.get('bos', '❌')}",
            f"FVG {passed.get('fvg', '❌')}",
            f"RR {signal.risk.risk_reward}",
            f"Entry {signal.risk.entry}",
            f"Stop {signal.risk.stop_loss}",
            f"TP1 {signal.risk.take_profit_1}",
            f"TP2 {signal.risk.take_profit_2}",
        ]
        return "\n".join(lines)
