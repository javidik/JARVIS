# Configuration Guide

ITS reads environment variables with the `ITS_` prefix and can also load `its/config/config.yaml`.

Key settings:

- `ITS_EXCHANGE_NAME`: `bybit` or `binance`.
- `ITS_SYMBOLS`: symbols to scan.
- `ITS_TIMEFRAMES`: candle timeframes.
- `ITS_SCORE_THRESHOLD`: minimum institutional score, default `90`.
- `ITS_DATABASE_URL`: SQLAlchemy async PostgreSQL URL.
- `ITS_TELEGRAM_TOKEN` and `ITS_TELEGRAM_CHAT_ID`: Telegram delivery settings.
