# Deployment Guide

1. Copy `.env.example` to `.env` and fill exchange, database, and Telegram values.
2. Start dependencies with `docker compose up postgres`.
3. Run migrations once Alembic is connected to the target database.
4. Start the app with `docker compose up app`.
5. Keep paper-trading mode enabled until execution, protection orders, and monitoring are validated.
