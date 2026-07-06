from datetime import UTC, datetime
from decimal import Decimal

from its.application.factory import build_market_data_source
from its.config.settings import Settings
from its.domain.models import Candle
from its.infrastructure.exchange.ccxt_adapter import OKXAdapter
from its.infrastructure.exchange.paper import PaperExchangeAdapter
from its.infrastructure.market_data.rest import RestMarketDataSource


def test_rest_market_data_source_parses_mapping_rows():
    row = {
        "opened_at": "2026-01-01T00:00:00+00:00",
        "open": "100",
        "high": "110",
        "low": "90",
        "close": "105",
        "volume": "1234",
    }
    candle = RestMarketDataSource._parse_row("BTCUSDT", "15m", row)
    assert candle == Candle(
        "BTCUSDT",
        "15m",
        datetime(2026, 1, 1, tzinfo=UTC),
        Decimal("100"),
        Decimal("110"),
        Decimal("90"),
        Decimal("105"),
        Decimal("1234"),
    )


def test_rest_market_data_source_parses_exchange_style_rows():
    candle = RestMarketDataSource._parse_row(
        "ETHUSDT", "1h", [1767225600000, "10", "11", "9", "10.5", "99"]
    )
    assert candle.symbol == "ETHUSDT"
    assert candle.close == Decimal("10.5")
    assert candle.opened_at.tzinfo == UTC


def test_build_market_data_source_uses_exchange_by_default():
    exchange = PaperExchangeAdapter()
    source = build_market_data_source(Settings(), exchange)
    assert source is exchange


def test_build_market_data_source_prepares_external_rest_adapter():
    settings = Settings(market_data_source="rest", market_data_base_url="https://data.example")
    source = build_market_data_source(settings, PaperExchangeAdapter())
    assert isinstance(source, RestMarketDataSource)


def test_okx_adapter_is_registered_for_ccxt():
    assert OKXAdapter.exchange_id == "okx"
