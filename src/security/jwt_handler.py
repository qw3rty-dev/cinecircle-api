from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.db import get_db
from src.models import User

SECRET_KEY = settings.SECRET_KEY.get_secret_value()
ALGORITHM = settings.ALGORITHM

if not SECRET_KEY:
    raise ValueError("SECRET_KEY environment variable is not set")
if not ALGORITHM:
    raise ValueError("SECRET_KEY environment variable is not set")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/v1/auth/login")
oauth2_scheme_optional = OAuth2PasswordBearer(
    tokenUrl="/v1/auth/login", auto_error=False
)


def create_token_access(user_id: int):
    expire = datetime.now(UTC) + timedelta(minutes=30)
    payload = {"sub": str(user_id),
               "exp": expire, 
               "token_type": "access"}

    return jwt.encode(payload, SECRET_KEY, ALGORITHM)

def create_refresh_token(user_id: int):
    expire = datetime.now(UTC) + timedelta(days=7)
    payload = {"sub": str(user_id),
               "exp": expire, 
               "token_type": "refresh"}
    return jwt.encode(payload, SECRET_KEY, ALGORITHM)

def _verify_token(token: str, expected_type: str):
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp", "token_type"]},
        )
        if payload["token_type"] != expected_type:
            raise jwt.InvalidTokenError("Wrong token type")

        return int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid {expected_type} token"
        )


def verify_token_access(token: str):
    return _verify_token(token, "access")


def verify_refresh_token(token: str):
    return _verify_token(token, "refresh")


async def get_current_user(
    token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
):
    current_user_id = verify_token_access(token)
    current_user = await db.scalar(
        select(User).where(User.id == current_user_id, User.is_deleted.is_(False))
    )
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    return current_user


async def get_current_user_optional(
    token: str = Depends(oauth2_scheme_optional), db: AsyncSession = Depends(get_db)
):
    if not token:
        return None
    current_user_id = verify_token_access(token)
    current_user = await db.scalar(
        select(User).where(User.id == current_user_id, User.is_deleted.is_(False))
    )
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    return current_user


async def get_current_admin(current_user: User = Depends(get_current_user)):

    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required"
        )
    return current_user


def get_current_verified_user(current_user: User = Depends(get_current_user)):

    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email to use this feature.",
        )
    return current_user




