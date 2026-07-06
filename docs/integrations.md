# Integrations

## Market-data API sources

Business logic depends on the `MarketDataSource` port, not on a concrete vendor. Configure `ITS_MARKET_DATA_SOURCE` with one of:

- `exchange`: use the configured execution exchange for OHLCV data.
- `paper`: same as the safe paper exchange default.
- `rest`: use `RestMarketDataSource` against a normalized HTTP API.

For `rest`, configure:

- `ITS_MARKET_DATA_BASE_URL`: base URL of the market-data service.
- `ITS_MARKET_DATA_API_KEY`: optional bearer token.
- `ITS_MARKET_DATA_TIMEOUT_SECONDS`: request timeout.

The normalized endpoint is `GET /ohlcv?symbol=BTCUSDT&timeframe=15m&limit=200`. It must return either a JSON array or an object with a `candles` array. Rows can be objects with `opened_at`, `open`, `high`, `low`, `close`, `volume`, or exchange-style arrays `[timestamp_ms, open, high, low, close, volume]`.

## OKX exchange API

Set:

```bash
ITS_EXCHANGE_NAME=okx
ITS_EXCHANGE_API_KEY=...
ITS_EXCHANGE_API_SECRET=...
ITS_EXCHANGE_PASSPHRASE=...
ITS_SANDBOX=true
```

The OKX adapter is implemented via CCXT and receives the OKX passphrase through the CCXT `password` field. Keep `ITS_SANDBOX=true` until OKX testnet order, stop-loss, take-profit, precision, and margin-mode behavior has been verified end to end.
