"""Application settings loaded from environment and optional YAML."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError:  # pragma: no cover - dependency is installed in packaged runtime
    yaml = None  # type: ignore[assignment]


@dataclass(slots=True)
class Settings:
    """Runtime configuration with dependency-light defaults for paper trading."""

    exchange_name: str = "paper"
    exchange_api_key: str = ""
    exchange_api_secret: str = ""
    exchange_passphrase: str = ""
    sandbox: bool = True
    market_data_source: str = "exchange"
    market_data_base_url: str = ""
    market_data_api_key: str = ""
    market_data_timeout_seconds: float = 10.0
    symbols: list[str] = field(default_factory=lambda: ["BTCUSDT", "ETHUSDT"])
    timeframes: list[str] = field(default_factory=lambda: ["15m", "1h", "4h"])
    score_threshold: int = 90
    score_weights: dict[str, int] = field(
        default_factory=lambda: {
            "trend": 20,
            "sweep": 20,
            "bos": 15,
            "fvg": 15,
            "volume": 10,
            "atr": 10,
            "rr": 10,
            "session": 10,
        }
    )
    database_url: str = "postgresql+asyncpg://its:its@postgres:5432/its"
    telegram_token: str = ""
    telegram_chat_id: str = ""
    account_equity: Decimal = Decimal("10000")

    def __post_init__(self) -> None:
        self.exchange_name = os.getenv("ITS_EXCHANGE_NAME", self.exchange_name)
        self.exchange_api_key = os.getenv("ITS_EXCHANGE_API_KEY", self.exchange_api_key)
        self.exchange_api_secret = os.getenv("ITS_EXCHANGE_API_SECRET", self.exchange_api_secret)
        self.exchange_passphrase = os.getenv("ITS_EXCHANGE_PASSPHRASE", self.exchange_passphrase)
        self.sandbox = _env_bool("ITS_SANDBOX", self.sandbox)
        self.market_data_source = os.getenv("ITS_MARKET_DATA_SOURCE", self.market_data_source)
        self.market_data_base_url = os.getenv("ITS_MARKET_DATA_BASE_URL", self.market_data_base_url)
        self.market_data_api_key = os.getenv("ITS_MARKET_DATA_API_KEY", self.market_data_api_key)
        self.market_data_timeout_seconds = float(
            os.getenv("ITS_MARKET_DATA_TIMEOUT_SECONDS", str(self.market_data_timeout_seconds))
        )
        self.database_url = os.getenv("ITS_DATABASE_URL", self.database_url)
        self.telegram_token = os.getenv("ITS_TELEGRAM_TOKEN", self.telegram_token)
        self.telegram_chat_id = os.getenv("ITS_TELEGRAM_CHAT_ID", self.telegram_chat_id)
        self.score_threshold = int(os.getenv("ITS_SCORE_THRESHOLD", str(self.score_threshold)))
        self.account_equity = Decimal(os.getenv("ITS_ACCOUNT_EQUITY", str(self.account_equity)))

    @classmethod
    def from_yaml(cls, path: Path) -> Settings:
        if not path.exists() or yaml is None:
            return cls()
        data: dict[str, Any] = yaml.safe_load(path.read_text()) or {}
        return cls(**data)


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}
