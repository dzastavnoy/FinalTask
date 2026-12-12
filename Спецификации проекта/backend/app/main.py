from contextlib import asynccontextmanager
from fastapi import FastAPI
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings
from app.db.migrate import apply_migrations
from app.db.seed import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = AsyncConnectionPool(
        conninfo=settings.database_url,
        min_size=2,
        max_size=10,
        open=False,
    )
    await pool.open()
    async with pool.connection() as conn:
        await apply_migrations(conn)
        await seed_demo_data(conn)

    app.state.pool = pool
    yield
    await pool.close()


app = FastAPI(
    title="Warehouse System API",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


@app.get("/api/v1/health", tags=["System"])
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


