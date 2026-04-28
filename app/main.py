"""FastAPI application — Bitespeed Identity Reconciliation service."""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import Depends, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import engine, get_db
from app.models import Base
from app.schemas import IdentifyRequest, IdentifyResponse
from app.service import identify


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Auto-create tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Bitespeed Identity Reconciliation",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/identify", response_model=IdentifyResponse)
async def identify_contact(
    payload: IdentifyRequest,
    db: AsyncSession = Depends(get_db),
) -> IdentifyResponse:
    return await identify(db, payload.email, payload.phoneNumber)
