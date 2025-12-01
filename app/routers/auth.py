from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.auth_utils import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    authenticate_user,
    create_access_token,
    get_current_user,
    get_password_hash,
)
from app.database import get_db
from app.models import User


router = APIRouter()


@router.post(
    "/register",
    response_model=schemas.UserRead,
    summary="Регистрация нового пользователя",
    description="Создает нового пользователя с хешированием пароля.",
)
async def register_user(user_in: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    # Проверяем, что пользователя с таким username ещё нет
    from sqlalchemy import select

    result = await db.execute(select(User).where(User.username == user_in.username))
    existing = result.scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Пользователь с таким username уже существует")

    db_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


@router.post(
    "/login",
    response_model=schemas.Token,
    summary="Логин и получение JWT-токена",
    description="Проверяет логин и пароль и возвращает JWT-токен доступа.",
)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    user = await authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверное имя пользователя или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=access_token_expires)
    return schemas.Token(access_token=access_token)


@router.get(
    "/me",
    response_model=schemas.UserRead,
    summary="Текущий пользователь",
    description="Возвращает данные текущего аутентифицированного пользователя.",
)
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user


