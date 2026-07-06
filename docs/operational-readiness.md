# Operational Readiness

Short answer: the current repository is a working paper-trading foundation, not a live-money trading system.

## Works now

- The application graph can be built without real exchange or Telegram credentials.
- A deterministic `PaperExchangeAdapter` can fetch synthetic candles, record paper orders, and record stop/take-profit protection requests.
- The scanner can run once or continuously through `scripts/run_scanner.py`.
- Strategy, score, risk, Telegram formatting, paper exchange, scheduler, and retry boundaries are covered by unit tests.

## Must be finished before live trading

- Exchange-specific live protection orders must be implemented and verified on Bybit/Binance testnets.
- SQLAlchemy signal rehydration must be completed for process restarts and Telegram callbacks.
- Alembic migrations must be added for every persistent table.
- Real-time candle scheduling must be aligned to exchange candle close times rather than fixed polling only.
- Slippage, fees, min quantity, leverage, margin mode, and symbol precision must be enforced from exchange metadata.
- Position monitoring, break-even, trailing stop, and recovery after disconnects must be tested against testnet.

## Safe default

The default dependency graph uses the paper adapter. This is intentional: the system should be able to run safely in local development and CI before credentials are configured.
