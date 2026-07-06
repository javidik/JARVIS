"""Async market scanning scheduler with bounded retries and graceful cancellation."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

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

from its.application.services import TradingService

log = structlog.get_logger(__name__)


async def retry_async(operation: Callable[[], Awaitable[None]], attempts: int = 3) -> None:
    """Run an async operation with exponential backoff, logging final failure."""

    for attempt in range(1, attempts + 1):
        try:
            await operation()
            return
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - scheduler boundary must isolate failures
            log.warning("scheduled_operation_failed", attempt=attempt, error=str(exc))
            if attempt == attempts:
                log.error("scheduled_operation_exhausted", attempts=attempts, error=str(exc))
                return
            await asyncio.sleep(2 ** (attempt - 1))


class MarketScanScheduler:
    """Continuously scans configured symbols/timeframes without crashing the process."""

    def __init__(
        self,
        service: TradingService,
        symbols: list[str],
        timeframes: list[str],
        interval_seconds: float = 60.0,
    ) -> None:
        self.service = service
        self.symbols = symbols
        self.timeframes = timeframes
        self.interval_seconds = interval_seconds
        self._stopping = asyncio.Event()

    def stop(self) -> None:
        self._stopping.set()

    async def run_forever(self) -> None:
        while not self._stopping.is_set():
            await self.run_once()
            try:
                await asyncio.wait_for(self._stopping.wait(), timeout=self.interval_seconds)
            except TimeoutError:
                continue

    async def run_once(self) -> None:
        tasks = [
            retry_async(
                lambda symbol=symbol, timeframe=timeframe: self.service.scan_symbol(
                    symbol, timeframe
                )
            )
            for symbol in self.symbols
            for timeframe in self.timeframes
        ]
        await asyncio.gather(*tasks)
