"""CCXT-backed exchange adapters."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

try:
    import ccxt.async_support as ccxt
except ModuleNotFoundError:  # pragma: no cover - dependency is installed in packaged runtime
    ccxt = None  # type: ignore[assignment]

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

from its.domain.models import Candle
from its.domain.ports import Exchange

log = structlog.get_logger(__name__)


class CCXTExchangeAdapter(Exchange):
    exchange_id = ""

    def __init__(
        self,
        api_key: str = "",
        secret: str = "",
        sandbox: bool = True,
        password: str = "",
    ) -> None:
        if ccxt is None:
            raise RuntimeError("ccxt is required for live exchange adapters")
        klass = getattr(ccxt, self.exchange_id)
        config: dict[str, Any] = {"apiKey": api_key, "secret": secret, "enableRateLimit": True}
        if password:
            config["password"] = password
        self.client = klass(config)
        if sandbox and hasattr(self.client, "set_sandbox_mode"):
            self.client.set_sandbox_mode(True)

    async def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> tuple[Candle, ...]:
        for attempt in range(3):
            try:
                rows: list[list[Any]] = await self.client.fetch_ohlcv(
                    symbol, timeframe, limit=limit
                )
                return tuple(
                    Candle(
                        symbol,
                        timeframe,
                        datetime.fromtimestamp(r[0] / 1000, UTC),
                        Decimal(str(r[1])),
                        Decimal(str(r[2])),
                        Decimal(str(r[3])),
                        Decimal(str(r[4])),
                        Decimal(str(r[5])),
                    )
                    for r in rows
                )
            except (
                Exception
            ) as exc:  # noqa: BLE001 - adapter boundary logs and retries third-party failures
                log.warning("exchange_fetch_failed", attempt=attempt + 1, error=str(exc))
                await asyncio.sleep(2**attempt)
        return tuple()

    async def create_order(
        self, symbol: str, side: str, quantity: Decimal, entry: Decimal | None = None
    ) -> str:
        order_type = "limit" if entry is not None else "market"
        order = await self.client.create_order(
            symbol, order_type, side.lower(), float(quantity), float(entry) if entry else None
        )
        return str(order["id"])

    async def place_protection(
        self, symbol: str, order_id: str, stop_loss: Decimal, take_profit: Decimal
    ) -> None:
        log.info(
            "protection_requested",
            symbol=symbol,
            order_id=order_id,
            stop_loss=str(stop_loss),
            take_profit=str(take_profit),
        )


class BybitAdapter(CCXTExchangeAdapter):
    exchange_id = "bybit"


class BinanceAdapter(CCXTExchangeAdapter):
    exchange_id = "binance"


class OKXAdapter(CCXTExchangeAdapter):
    exchange_id = "okx"
