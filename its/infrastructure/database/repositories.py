"""Repository implementations."""

from __future__ import annotations

from typing import Any
from uuid import UUID

try:
    from sqlalchemy.ext.asyncio import AsyncSession
except ModuleNotFoundError:  # pragma: no cover - installed in packaged runtime
    AsyncSession = Any  # type: ignore[misc,assignment]

from its.domain.models import Signal
from its.domain.ports import SignalRepository


class InMemorySignalRepository(SignalRepository):
    def __init__(self) -> None:
        self.items: dict[UUID, Signal] = {}

    async def save_signal(self, signal: Signal) -> None:
        self.items[signal.id] = signal

    async def get_signal(self, signal_id: UUID) -> Signal | None:
        return self.items.get(signal_id)


class SQLAlchemySignalRepository(SignalRepository):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def save_signal(self, signal: Signal) -> None:
        from its.infrastructure.database.models import SignalRecord

        record = SignalRecord(
            id=signal.id,
            symbol=signal.symbol,
            timeframe=signal.timeframe,
            side=signal.side.value,
            status=signal.status.value,
            score=signal.score.total,
            payload={
                "risk": {"entry": str(signal.risk.entry), "stop_loss": str(signal.risk.stop_loss)}
            },
        )
        await self.session.merge(record)
        await self.session.commit()

    async def get_signal(self, signal_id: UUID) -> Signal | None:
        # Full rehydration is intentionally deferred until persistent execution is enabled.
        return None
