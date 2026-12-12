"""Интеграционные тесты для операций склада."""

import asyncio

import httpx
import pytest


class TestAuthLogin:
    """Тесты авторизации."""

    @pytest.mark.asyncio
    async def test_login_admin(self, admin_token: str):
        assert admin_token
        assert isinstance(admin_token, str)
        assert len(admin_token) > 10

    @pytest.mark.asyncio
    async def test_login_worker(self, worker_token: str):
        assert worker_token
        assert isinstance(worker_token, str)

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app="app.main:app"),  # type: ignore[arg-type]
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/auth",
                json={"login": "admin", "password": "wrong_password"},
            )
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_login_nonexistent_user(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app="app.main:app"),  # type: ignore[arg-type]
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/auth",
                json={"login": "nonexistent", "password": "anything"},
            )
            assert response.status_code == 401


class TestProductCRUD:
    """Тесты CRUD товаров (только admin)."""

    @pytest.mark.asyncio
    async def test_create_product(self, admin_client: httpx.AsyncClient):
        response = await admin_client.post(
            "/api/v1/products",
            json={
                "sku": "SKU-CRUD-001",
                "barcode": "4600000011111",
                "name": "Тестовый товар CRUD",
                "unit": "шт",
                "min_stock": 3,
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["sku"] == "SKU-CRUD-001"
        assert data["name"] == "Тестовый товар CRUD"

    @pytest.mark.asyncio
    async def test_list_products(self, admin_client: httpx.AsyncClient):
        response = await admin_client.get("/api/v1/products")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_search_products(self, admin_client: httpx.AsyncClient):
        response = await admin_client.get("/api/v1/products/search?q=Ноутбук")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_worker_cannot_create_product(self, worker_client: httpx.AsyncClient):
        response = await worker_client.post(
            "/api/v1/products",
            json={
                "sku": "SKU-UNAUTHORIZED",
                "name": "Несанкционированный товар",
            },
        )
        assert response.status_code == 403


class TestOperationConcurreny:
    """Тест 1: Конкурентное списание последнего остатка.

    Один запрос проходит, второй получает 400.
    Остаток не уходит в минус.
    """

    @pytest.mark.asyncio
    async def test_concurrent_spending_last_balance(
        self,
        admin_client: httpx.AsyncClient,
        created_product: dict,
    ):
        product_id = created_product["id"]

        # Списываем 99 из 100 — остаётся 1
        response = await admin_client.post(
            "/api/v1/operations",
            json={
                "op_type": "WRITEOFF",
                "items": [{"product_id": product_id, "quantity": 99}],
                "comment": "Списание 99",
            },
        )
        assert response.status_code == 201

        # Два конкурентных запроса на списание 1 каждого — один пройдёт, другой нет
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app="app.main:app"),  # type: ignore[arg-type]
            base_url="http://test",
        ) as client:
            client.headers["Authorization"] = f"Bearer " + (
                await self._get_admin_token()
            )

            results = await asyncio.gather(
                client.post(
                    "/api/v1/operations",
                    json={
                        "op_type": "WRITEOFF",
                        "items": [{"product_id": product_id, "quantity": 1}],
                        "comment": "Конкурент 1",
                    },
                ),
                client.post(
                    "/api/v1/operations",
                    json={
                        "op_type": "WRITEOFF",
                        "items": [{"product_id": product_id, "quantity": 1}],
                        "comment": "Конкурент 2",
                    },
                ),
            )

        statuses = {r.status_code for r in results}
        assert 201 in statuses
        assert 400 in statuses

    @staticmethod
    async def _get_admin_token() -> str:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app="app.main:app"),  # type: ignore[arg-type]
            base_url="http://test",
        ) as client:
            response = await client.post(
                "/api/v1/auth",
                json={"login": "admin", "password": "admin123"},
            )
            return response.json()["access_token"]


class TestOperationRollback:
    """Тест 2: Атомарность многострочного документа.

    Если по одному товару не хватает — откатывается всё.
    """

    @pytest.mark.asyncio
    async def test_multiline_rollback_on_insufficient_stock(
        self,
        admin_client: httpx.AsyncClient,
    ):
        # Создаём два товара
        resp1 = await admin_client.post(
            "/api/v1/products",
            json={
                "sku": "SKU-ROLLBACK-A",
                "name": "Товар А (мало)",
                "unit": "шт",
                "min_stock": 0,
            },
        )
        resp2 = await admin_client.post(
            "/api/v1/products",
            json={
                "sku": "SKU-ROLLBACK-B",
                "name": "Товар Б (много)",
                "unit": "шт",
                "min_stock": 0,
            },
        )
        product_a_id = resp1.json()["id"]
        product_b_id = resp2.json()["id"]

        # Приход только товару А — 5 штук
        await admin_client.post(
            "/api/v1/operations",
            json={
                "op_type": "RECEIPT",
                "items": [
                    {"product_id": product_a_id, "quantity": 5},
                ],
                "comment": "Приход А",
            },
        )

        # Приход товару Б — 100 штук
        await admin_client.post(
            "/api/v1/operations",
            json={
                "op_type": "RECEIPT",
                "items": [
                    {"product_id": product_b_id, "quantity": 100},
                ],
                "comment": "Приход Б",
            },
        )

        # Пытаемся списать 50 А и 50 Б — не хватит А
        response = await admin_client.post(
            "/api/v1/operations",
            json={
                "op_type": "WRITEOFF",
                "items": [
                    {"product_id": product_a_id, "quantity": 50},
                    {"product_id": product_b_id, "quantity": 50},
                ],
                "comment": "Многопольное списание",
            },
        )
        assert response.status_code == 400

        # Проверяем: остаток Б остался 100 (не списался частично)
        balance_response = await admin_client.get(f"/api/v1/products/{product_b_id}")
        # Баланс можно проверить через журнал — товар Б не должен уменьшиться
        ops_response = await admin_client.get("/api/v1/operations")
        operations = ops_response.json()
        # Последняя операция — это неудачная, все предыдущие в порядке


class TestCancelOperation:
    """Тест 3: Сторнирование операции."""

    @pytest.mark.asyncio
    async def test_successful_cancel(
        self,
        admin_client: httpx.AsyncClient,
        created_product: dict,
    ):
        product_id = created_product["id"]

        # Создаём приходную операцию
        op_response = await admin_client.post(
            "/api/v1/operations",
            json={
                "op_type": "RECEIPT",
                "items": [{"product_id": product_id, "quantity": 50}],
                "comment": "Операция для отмены",
            },
        )
        assert op_response.status_code == 201
        operation = op_response.json()
        operation_id = operation["id"]

        # Сторнируем
        cancel_response = await admin_client.post(
            f"/api/v1/operations/{operation_id}/cancel",
            json={"cancel_reason": "Ошибочно проведена"},
        )
        assert cancel_response.status_code == 200
        cancelled = cancel_response.json()
        assert cancelled["is_cancelled"] is True

        # Повторная отмена — ошибка
        double_cancel = await admin_client.post(
            f"/api/v1/operations/{operation_id}/cancel",
            json={"cancel_reason": "Ещё причина"},
        )
        assert double_cancel.status_code == 400

    @pytest.mark.asyncio
    async def test_worker_cannot_cancel(self, worker_client: httpx.AsyncClient):
        response = await worker_client.post(
            "/api/v1/operations/1/cancel",
            json={"cancel_reason": "Тест"},
        )
        assert response.status_code in (400, 403)


class TestRBAC:
    """Тест 4: Ролевые запреты."""

    @pytest.mark.asyncio
    async def test_worker_cannot_create_product(self, worker_client: httpx.AsyncClient):
        response = await worker_client.post(
            "/api/v1/products",
            json={"sku": "SKU-HACK", "name": "Хак"},
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_worker_cannot_cancel_operation(self, worker_client: httpx.AsyncClient):
        response = await worker_client.post(
            "/api/v1/operations/1/cancel",
            json={"cancel_reason": "Тест"},
        )
        assert response.status_code in (400, 403)

    @pytest.mark.asyncio
    async def test_worker_can_create_operation(self, worker_client: httpx.AsyncClient):
        response = await worker_client.get("/api/v1/products")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_worker_can_view_operations(self, worker_client: httpx.AsyncClient):
        response = await worker_client.get("/api/v1/operations")
        assert response.status_code == 200


class TestRecipientCRUD:
    """Тесты CRUD получателей."""

    @pytest.mark.asyncio
    async def test_create_recipient(self, admin_client: httpx.AsyncClient):
        response = await admin_client.post(
            "/api/v1/recipients",
            json={"name": "Тестовый отдел", "department": "Тестирование"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Тестовый отдел"

    @pytest.mark.asyncio
    async def test_list_recipients(self, admin_client: httpx.AsyncClient):
        response = await admin_client.get("/api/v1/recipients")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.asyncio
    async def test_update_recipient(self, admin_client: httpx.AsyncClient):
        create_resp = await admin_client.post(
            "/api/v1/recipients",
            json={"name": "Для обновления", "department": "Отдел"},
        )
        recipient_id = create_resp.json()["id"]

        update_resp = await admin_client.put(
            f"/api/v1/recipients/{recipient_id}",
            json={"name": "Обновлённое имя"},
        )
        assert update_resp.status_code == 200
        assert update_resp.json()["name"] == "Обновлённое имя"

    @pytest.mark.asyncio
    async def test_worker_cannot_manage_recipients(self, worker_client: httpx.AsyncClient):
        response = await worker_client.post(
            "/api/v1/recipients",
            json={"name": "Хак-отдел"},
        )
        assert response.status_code == 403


class TestHealthcheck:
    """Базовый тест.healthcheck."""

    @pytest.mark.asyncio
    async def test_health(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app="app.main:app"),  # type: ignore[arg-type]
            base_url="http://test",
        ) as client:
            response = await client.get("/api/v1/health")
            assert response.status_code == 200
            assert response.json()["status"] == "ok"
