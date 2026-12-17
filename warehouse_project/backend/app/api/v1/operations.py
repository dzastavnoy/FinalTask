from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import get_current_user, require_admin
from app.repositories import operation_repo
from app.services.warehouse_service import (
    OperationItemIn,
    WarehouseError,
    cancel_stock_operation,
    execute_stock_operation,
)

router = APIRouter(prefix="/operations", tags=["Operations"])


@router.get("", response_model=list[dict])
async def list_operations(
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        operations = await operation_repo.get_all_operations(conn)
    return operations


@router.get("/{operation_id}", response_model=dict)
async def get_operation(
    operation_id: int,
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        operation = await operation_repo.get_operation_with_items(conn, operation_id)

    if operation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Операция id={operation_id} не найдена",
        )
    return operation


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_operation(
    body: dict,
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    op_type = body.get("op_type")
    items = body.get("items", [])
    recipient_id = body.get("recipient_id")
    comment = body.get("comment")
    client_operation_id = body.get("client_operation_id")
    warehouse_id = body.get("warehouse_id")
    source_warehouse_id = body.get("source_warehouse_id")
    target_warehouse_id = body.get("target_warehouse_id")

    normalized_items = [
        OperationItemIn(product_id=item["product_id"], quantity=Decimal(str(item["quantity"])))
        for item in items
    ]

    async with pool.connection() as conn:
        try:
            operation_id = await execute_stock_operation(
                conn,
                op_type=op_type,
                user_id=user["id"],
                items=normalized_items,
                recipient_id=recipient_id,
                comment=comment,
                client_operation_id=client_operation_id,
                warehouse_id=warehouse_id,
                source_warehouse_id=source_warehouse_id,
                target_warehouse_id=target_warehouse_id,
            )
        except WarehouseError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    async with pool.connection() as conn:
        operation = await operation_repo.get_operation_with_items(conn, operation_id)

    return operation


@router.post("/{operation_id}/cancel", response_model=dict)
async def cancel_operation(
    operation_id: int,
    body: dict,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    cancel_reason = body.get("cancel_reason", "")

    async with pool.connection() as conn:
        try:
            await cancel_stock_operation(
                conn,
                operation_id=operation_id,
                admin_user_id=user["id"],
                cancel_reason=cancel_reason,
            )
        except WarehouseError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    async with pool.connection() as conn:
        operation = await operation_repo.get_operation_with_items(conn, operation_id)

    return operation
