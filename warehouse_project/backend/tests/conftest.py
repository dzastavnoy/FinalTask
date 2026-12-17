import asyncio
import sys
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings
from app.db.migrate import apply_migrations
from app.main import app

# Fix for Windows: psycopg_pool doesn't support ProactorEventLoop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

TEST_DB_URL = settings.database_url


@pytest_asyncio.fixture
async def pool() -> AsyncGenerator[AsyncConnectionPool, None]:
    p = AsyncConnectionPool(
        conninfo=TEST_DB_URL,
        min_size=1,
        max_size=2,
        open=False,
    )
    await p.open()
    # Initialize the pool on the app state so endpoints can access it
    app.state.pool = p
    # Apply migrations to test database
    async with p.connection() as conn:
        await apply_migrations(conn)
    yield p
    await p.close()
    app.state.pool = None


@pytest_asyncio.fixture
async def conn(pool: AsyncConnectionPool) -> AsyncGenerator[AsyncConnection, None]:
    async with pool.connection() as conn:
        yield conn


@pytest_asyncio.fixture
async def admin_token(pool: AsyncConnectionPool) -> str:
    """Возвращает JWT токен администратора для тестов."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        follow_redirects=True,
    ) as client:
        response = await client.post(
            "/api/v1/auth",
            json={"login": "admin", "password": "admin123"},
        )
        response.raise_for_status()
        return response.json()["access_token"]


@pytest_asyncio.fixture
async def worker_token(pool: AsyncConnectionPool) -> str:
    """Возвращает JWT токен сотрудника склада для тестов."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        follow_redirects=True,
    ) as client:
        response = await client.post(
            "/api/v1/auth",
            json={"login": "worker", "password": "worker123"},
        )
        response.raise_for_status()
        return response.json()["access_token"]


@pytest_asyncio.fixture
async def admin_client(pool: AsyncConnectionPool, admin_token: str) -> AsyncGenerator[AsyncClient, None]:
    """AsyncClient с авторизацией администратора."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        follow_redirects=True,
    ) as client:
        client.headers["Authorization"] = f"Bearer {admin_token}"
        yield client


@pytest_asyncio.fixture
async def worker_client(pool: AsyncConnectionPool, worker_token: str) -> AsyncGenerator[AsyncClient, None]:
    """AsyncClient с авторизацией сотрудника склада."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        follow_redirects=True,
    ) as client:
        client.headers["Authorization"] = f"Bearer {worker_token}"
        yield client


@pytest_asyncio.fixture
async def default_warehouse_id(admin_client: AsyncClient) -> int:
    """Возвращает ID первого активного склада."""
    resp = await admin_client.get("/api/v1/warehouses")
    warehouses = resp.json()
    for wh in warehouses:
        if wh["is_active"]:
            return wh["id"]
    return warehouses[0]["id"]


@pytest_asyncio.fixture
async def created_product(
    admin_client: AsyncClient,
    default_warehouse_id: int,
) -> AsyncGenerator[dict, None]:
    """Создаёт тестовый товар и возвращает его данные."""
    response = await admin_client.post(
        "/api/v1/products",
        json={
            "sku": "SKU-TEST-001",
            "barcode": "4600000099999",
            "name": "Тестовый товар для автотестов",
            "unit": "шт",
            "min_stock": 5,
        },
    )
    response.raise_for_status()
    product = response.json()

    # Создаём начальный остаток через приходную операцию
    op_response = await admin_client.post(
        "/api/v1/operations",
        json={
            "op_type": "RECEIPT",
            "items": [{"product_id": product["id"], "quantity": 100}],
            "warehouse_id": default_warehouse_id,
            "comment": "Начальный остаток для теста",
        },
    )
    op_response.raise_for_status()

    yield product
    # Очистка: удаляем остаток
    await admin_client.post(
        "/api/v1/operations",
        json={
            "op_type": "WRITEOFF",
            "items": [{"product_id": product["id"], "quantity": 100}],
            "warehouse_id": default_warehouse_id,
            "comment": "Очистка теста",
        },
    )
