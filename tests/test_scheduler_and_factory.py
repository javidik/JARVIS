import asyncio

from its.application.factory import build_container
from its.infrastructure.exchange.paper import PaperExchangeAdapter
from its.infrastructure.scheduler.runner import MarketScanScheduler, retry_async


def test_paper_exchange_records_order_and_protection():
    async def scenario():
        exchange = PaperExchangeAdapter()
        order_id = await exchange.create_order("BTCUSDT", "LONG", 1)
        await exchange.place_protection("BTCUSDT", order_id, 95, 110)
        assert exchange.orders[0]["id"] == order_id
        assert exchange.protections[0]["order_id"] == order_id

    asyncio.run(scenario())


def test_scheduler_run_once_uses_container_dependencies():
    async def scenario():
        container = build_container()
        scheduler = MarketScanScheduler(container.trading_service, ["BTCUSDT"], ["15m"], 0.01)
        await scheduler.run_once()

    asyncio.run(scenario())


def test_retry_async_swallows_final_boundary_error():
    async def scenario():
        calls = 0

        async def failing_operation():
            nonlocal calls
            calls += 1
            raise RuntimeError("temporary failure")

        await retry_async(failing_operation, attempts=2)
        assert calls == 2

    asyncio.run(scenario())
