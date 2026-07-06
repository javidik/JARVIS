"""FastAPI composition root and health endpoints."""

from __future__ import annotations

from fastapi import FastAPI

app = FastAPI(title="Institutional Trading System", version="1.0.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
