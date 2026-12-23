"""Local HTTP entry point."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(openapi_url=None)


class HealthResponse(BaseModel):
    status: Literal["ok"]


@app.get("/health")
async def health() -> HealthResponse:
    """Report process liveness without probing providers or exposing settings."""
    return HealthResponse(status="ok")
