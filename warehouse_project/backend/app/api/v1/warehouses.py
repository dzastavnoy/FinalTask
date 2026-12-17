from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import get_current_user, require_admin
from app.repositories import warehouse_repo

router = APIRouter(prefix="/warehouses", tags=["Warehouses"])


@router.get("", response_model=list[dict])
async def list_warehouses(
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        warehouses = await warehouse_repo.get_all_warehouses(conn)
    return warehouses


@router.get("/{warehouse_id}", response_model=dict)
async def get_warehouse(
    warehouse_id: int,
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        warehouse = await warehouse_repo.get_warehouse_by_id(conn, warehouse_id)

    if warehouse is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Склад id={warehouse_id} не найден",
        )
    return warehouse


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_warehouse(
    body: dict,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    name = body.get("name")

    if not name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="name обязателен",
        )

    async with pool.connection() as conn:
        warehouse = await warehouse_repo.create_warehouse(conn, name=name)
    return warehouse


@router.put("/{warehouse_id}", response_model=dict)
async def update_warehouse(
    warehouse_id: int,
    body: dict,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    name = body.get("name")
    is_active = body.get("is_active")

    async with pool.connection() as conn:
        warehouse = await warehouse_repo.update_warehouse(
            conn, warehouse_id, name=name, is_active=is_active
        )

    if warehouse is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Склад id={warehouse_id} не найден",
        )
    return warehouse
