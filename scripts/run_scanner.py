"""Run the paper-trading market scanner once or continuously."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from its.application.factory import build_container
from its.infrastructure.scheduler.runner import MarketScanScheduler


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="scan once and exit")
    parser.add_argument("--interval", type=float, default=60.0, help="seconds between scans")
    args = parser.parse_args()

    container = build_container()
    scheduler = MarketScanScheduler(
        container.trading_service,
        container.settings.symbols,
        container.settings.timeframes,
        args.interval,
    )
    if args.once:
        await scheduler.run_once()
    else:
        await scheduler.run_forever()


if __name__ == "__main__":
    asyncio.run(main())
