from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import get_current_user, require_admin
from app.repositories import product_repo
from app.repositories import warehouse_repo

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", response_model=list[dict])
async def list_products(
    archived: bool = False,
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        products = await product_repo.get_all_products(conn, archived=archived)
    return products


@router.get("/search", response_model=list[dict])
async def search_products(
    q: str,
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        products = await product_repo.search_products(conn, q)
    return products


@router.get("/{product_id}", response_model=dict)
async def get_product(
    product_id: int,
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        product = await product_repo.get_product_by_id(conn, product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар id={product_id} не найден",
        )

    # Добавляем остатки по складам
    async with pool.connection() as conn:
        balances = await warehouse_repo.get_product_balances_for_product(conn, product_id)
    product["balances"] = balances
    return product


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_product(
    body: dict,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    sku = body.get("sku")
    barcode = body.get("barcode")
    name = body.get("name")
    unit = body.get("unit", "шт")
    min_stock = body.get("min_stock", 0)

    if not sku or not name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="sku и name обязательны",
        )

    async with pool.connection() as conn:
        try:
            product = await product_repo.create_product(
                conn,
                sku=sku,
                barcode=barcode,
                name=name,
                unit=unit,
                min_stock=Decimal(str(min_stock)),
            )
        except Exception as exc:
            if "unique" in str(exc).lower():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Товар с таким sku или barcode уже существует",
                )
            raise

    return product


@router.put("/{product_id}", response_model=dict)
async def update_product(
    product_id: int,
    body: dict,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    name = body.get("name")
    unit = body.get("unit")
    min_stock = body.get("min_stock")
    barcode = body.get("barcode")

    async with pool.connection() as conn:
        product = await product_repo.update_product(
            conn,
            product_id,
            name=name,
            unit=unit,
            min_stock=Decimal(str(min_stock)) if min_stock is not None else None,
            barcode=barcode,
        )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар id={product_id} не найден",
        )
    return product


@router.post("/{product_id}/archive", response_model=dict)
async def archive_product(
    product_id: int,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        product = await product_repo.archive_product(conn, product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар id={product_id} не найден",
        )
    return product
