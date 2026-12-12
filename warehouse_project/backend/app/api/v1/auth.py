from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.deps import TokenPayload, create_access_token, get_current_user
from app.core.security import verify_password
from app.repositories import user_repo

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("")
async def login(
    body: dict,
    request: Request,
):
    """Выдача JWT токена по логину и паролю."""
    pool = request.app.state.pool  # type: ignore[attr-defined]

    login_value = body.get("login", "")
    password = body.get("password", "")

    async with pool.connection() as conn:
        user = await user_repo.get_user_by_login(conn, login_value)

    if user is None or not verify_password(password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
        )

    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Пользователь деактивирован",
        )

    token = create_access_token(user["id"], user["login"], user["role"])
    return {"access_token": token, "token_type": "bearer"}
