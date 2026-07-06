"""Deterministic paper exchange for safe local and CI execution."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from its.domain.models import Candle
from its.domain.ports import Exchange


class PaperExchangeAdapter(Exchange):
    """A no-network exchange adapter that records orders and returns synthetic candles."""

    def __init__(self) -> None:
        self.orders: list[dict[str, str]] = []
        self.protections: list[dict[str, str]] = []

    async def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> tuple[Candle, ...]:
        start = datetime.now(UTC) - timedelta(minutes=15 * limit)
        rows: list[Candle] = []
        base = Decimal("100") if symbol.startswith("BTC") else Decimal("50")
        for idx in range(limit):
            price = base + Decimal(idx) * Decimal("0.2")
            rows.append(
                Candle(
                    symbol=symbol,
                    timeframe=timeframe,
                    opened_at=start + timedelta(minutes=15 * idx),
                    open=price,
                    high=price + Decimal("1.5"),
                    low=price - Decimal("1.5"),
                    close=price + Decimal("0.4"),
                    volume=Decimal("1000") + Decimal(idx),
                )
            )
        return tuple(rows)

    async def create_order(
        self, symbol: str, side: str, quantity: Decimal, entry: Decimal | None = None
    ) -> str:
        order_id = str(uuid4())
        self.orders.append(
            {
                "id": order_id,
                "symbol": symbol,
                "side": side,
                "quantity": str(quantity),
                "entry": str(entry) if entry is not None else "market",
            }
        )
        return order_id

    async def place_protection(
        self, symbol: str, order_id: str, stop_loss: Decimal, take_profit: Decimal
    ) -> None:
        self.protections.append(
            {
                "symbol": symbol,
                "order_id": order_id,
                "stop_loss": str(stop_loss),
                "take_profit": str(take_profit),
            }
        )
