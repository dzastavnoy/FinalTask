from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import get_current_user, require_admin
from app.repositories import recipient_repo

router = APIRouter(prefix="/recipients", tags=["Recipients"])


@router.get("", response_model=list[dict])
async def list_recipients(
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        recipients = await recipient_repo.get_all_recipients(conn)
    return recipients


@router.get("/{recipient_id}", response_model=dict)
async def get_recipient(
    recipient_id: int,
    user: dict = Depends(get_current_user),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        recipient = await recipient_repo.get_recipient_by_id(conn, recipient_id)

    if recipient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Получатель id={recipient_id} не найден",
        )
    return recipient


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_recipient(
    body: dict,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    name = body.get("name")
    department = body.get("department")

    if not name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="name обязателен",
        )

    async with pool.connection() as conn:
        recipient = await recipient_repo.create_recipient(conn, name=name, department=department)
    return recipient


@router.put("/{recipient_id}", response_model=dict)
async def update_recipient(
    recipient_id: int,
    body: dict,
    user: dict = Depends(require_admin),
    request: Request = None,  # type: ignore[assignment]
):
    pool = request.app.state.pool  # type: ignore[attr-defined]

    name = body.get("name")
    department = body.get("department")
    is_active = body.get("is_active")

    async with pool.connection() as conn:
        recipient = await recipient_repo.update_recipient(
            conn, recipient_id, name=name, department=department, is_active=is_active
        )

    if recipient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Получатель id={recipient_id} не найден",
        )
    return recipient
