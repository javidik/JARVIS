# Institutional Trading System (ITS) v1.0

ITS is a Clean Architecture Python 3.12 crypto futures trading platform MVP. It analyzes BTCUSDT and ETHUSDT across 15m, 1h, and 4h timeframes, scores only the Liquidity Sweep → Market Structure Shift → Fair Value Gap Retest strategy, sends Telegram confirmations, revalidates immediately before execution, and routes orders through replaceable exchange adapters.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest
uvicorn its.presentation.api:app --reload
```

## Architecture

```mermaid
flowchart TD
  API[Presentation: FastAPI / Telegram handlers] --> APP[Application use cases]
  APP --> DOM[Domain models and ports]
  APP --> STRAT[InstitutionalStrategy]
  STRAT --> MKT[Market Structure]
  STRAT --> LIQ[Liquidity]
  STRAT --> FVG[FVG]
  STRAT --> SCORE[Score]
  STRAT --> RISK[Risk]
  APP --> EX[Exchange port]
  EX --> BYBIT[Bybit CCXT adapter]
  EX --> BINANCE[Binance CCXT adapter]
  APP --> DB[Signal repository]
```

## Configuration

Configuration is loaded from `.env` with the `ITS_` prefix or from `its/config/config.yaml`. All score weights, symbols, timeframes, risk capital, Telegram credentials, and exchange selection are configurable.

## Safety

The default implementation is suitable for paper-trading composition and test harnesses. Live execution requires real credentials, exchange-specific protection order support, and persistent signal rehydration hardening.

## Integrations

Exchange execution can be configured for `paper`, `bybit`, `binance`, or `okx`. Market-data sourcing is separately configurable through the `MarketDataSource` port and can use the exchange or a normalized REST API. See `docs/integrations.md`.

## Operational Readiness

This repository currently runs as a paper-trading foundation, not as a live-money bot. The default dependency graph uses the deterministic paper exchange so the scanner can run safely without credentials. See `docs/operational-readiness.md` for the live-trading gap list.

Run one scanner pass:

```bash
python scripts/run_scanner.py --once
```
