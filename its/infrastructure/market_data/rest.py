"""REST market-data adapter for external normalized OHLCV APIs."""

from __future__ import annotations

import asyncio
import json
import urllib.parse
import urllib.request
from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from its.domain.models import Candle
from its.domain.ports import MarketDataSource


class RestMarketDataSource(MarketDataSource):
    """Fetch candles from a normalized HTTP API.

    The configured endpoint must return either a JSON list of candles or an object with a
    `candles` list. Each candle can be a mapping with OHLCV fields or an exchange-style
    sequence: `[timestamp_ms, open, high, low, close, volume]`.
    """

    def __init__(self, base_url: str, api_key: str = "", timeout_seconds: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

    async def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> tuple[Candle, ...]:
        return await asyncio.to_thread(self._fetch_sync, symbol, timeframe, limit)

    def _fetch_sync(self, symbol: str, timeframe: str, limit: int) -> tuple[Candle, ...]:
        query = urllib.parse.urlencode({"symbol": symbol, "timeframe": timeframe, "limit": limit})
        request = urllib.request.Request(f"{self.base_url}/ohlcv?{query}")
        if self.api_key:
            request.add_header("Authorization", f"Bearer {self.api_key}")
        with urllib.request.urlopen(
            request, timeout=self.timeout_seconds
        ) as response:  # noqa: S310
            payload = json.loads(response.read().decode("utf-8"))
        rows = payload.get("candles", payload) if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            raise ValueError("market data response must be a list or contain a candles list")
        return tuple(self._parse_row(symbol, timeframe, row) for row in rows)

    @staticmethod
    def _parse_row(symbol: str, timeframe: str, row: Mapping[str, Any] | list[Any]) -> Candle:
        if isinstance(row, Mapping):
            opened_at = row.get("opened_at") or row.get("timestamp") or row.get("time")
            return Candle(
                symbol=symbol,
                timeframe=timeframe,
                opened_at=RestMarketDataSource._parse_time(opened_at),
                open=Decimal(str(row["open"])),
                high=Decimal(str(row["high"])),
                low=Decimal(str(row["low"])),
                close=Decimal(str(row["close"])),
                volume=Decimal(str(row["volume"])),
            )
        return Candle(
            symbol=symbol,
            timeframe=timeframe,
            opened_at=datetime.fromtimestamp(float(Decimal(str(row[0])) / Decimal("1000")), UTC),
            open=Decimal(str(row[1])),
            high=Decimal(str(row[2])),
            low=Decimal(str(row[3])),
            close=Decimal(str(row[4])),
            volume=Decimal(str(row[5])),
        )

    @staticmethod
    def _parse_time(value: object) -> datetime:
        if isinstance(value, datetime):
            return value if value.tzinfo else value.replace(tzinfo=UTC)
        if isinstance(value, int | float | Decimal):
            number = Decimal(str(value))
            if number > Decimal("100000000000"):
                number = number / Decimal("1000")
            return datetime.fromtimestamp(number, UTC)
        if isinstance(value, str):
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        raise ValueError("candle timestamp is required")
