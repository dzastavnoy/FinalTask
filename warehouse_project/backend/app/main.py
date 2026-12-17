import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from psycopg_pool import AsyncConnectionPool

from app.api.deps import create_access_token
from app.api.v1 import auth, products, recipients, operations, warehouses, reports
from app.core.config import settings, logger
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
    try:
        async with pool.connection() as conn:
            await apply_migrations(conn)
            await seed_demo_data(conn)
    except Exception:
        logger.exception("Ошибка при запуске миграций/сидов")
        await pool.close()
        raise

    app.state.pool = pool
    logger.info("Backend запущен, пул БД инициализирован")
    yield
    await pool.close()
    logger.info("Backend остановлен, пул БД закрыт")


app = FastAPI(
    title="Warehouse System API",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# CORS — разрешаем запросы с фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health", tags=["System"])
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


# Подключение роутеров
app.include_router(auth.router, prefix="/api/v1")
app.include_router(products.router, prefix="/api/v1")
app.include_router(recipients.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
app.include_router(warehouses.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
