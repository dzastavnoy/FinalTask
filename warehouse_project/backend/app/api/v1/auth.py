import time
from collections import defaultdict

from fastapi import APIRouter, HTTPException, Request, status

from app.api.deps import create_access_token
from app.core.security import verify_password
from app.repositories import user_repo
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Auth"])

# Простой rate limiting: max 10 attempts per IP per minute
_rate_limit_store: dict[str, list[float]] = defaultdict(list)
_RATE_LIMIT_MAX = 10
_RATE_LIMIT_WINDOW = 60  # seconds


def _check_rate_limit(ip: str) -> None:
    """Проверка rate limiting для IP-адреса."""
    now = time.time()
    timestamps = _rate_limit_store[ip]
    # Удаляем старые записи за пределами окна
    _rate_limit_store[ip] = [t for t in timestamps if now - t < _RATE_LIMIT_WINDOW]
    if len(_rate_limit_store[ip]) >= _RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Слишком много попыток входа. Попробуйте позже",
        )


def _record_attempt(ip: str) -> None:
    """Запись попытки входа."""
    _rate_limit_store[ip].append(time.time())


@router.post("", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    request: Request,
):
    """Выдача JWT токена по логину и паролю."""
    # Rate limiting по IP
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    pool = request.app.state.pool  # type: ignore[attr-defined]

    async with pool.connection() as conn:
        user = await user_repo.get_user_by_login(conn, body.login)

    if user is None or not verify_password(body.password, user["password_hash"]):
        _record_attempt(client_ip)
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
    return TokenResponse(access_token=token)
