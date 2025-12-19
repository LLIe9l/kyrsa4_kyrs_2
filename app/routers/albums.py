from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app import schemas
from app.auth_utils import get_current_user
from app.database import get_db
from app.models import Album, Artist, User


router = APIRouter()


@router.get(
    "/",
    response_model=List[schemas.AlbumRead],
    summary="Список альбомов текущего пользователя",
    description="Возвращает все альбомы, созданные текущим аутентифицированным пользователем.",
    responses={
        422: {"description": "Ошибка валидации данных"},
    },
)
async def list_albums(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Album).where(Album.owner_id == current_user.id)
    result = await db.execute(query)
    albums = result.scalars().all()
    return albums


@router.post(
    "/",
    response_model=schemas.AlbumRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать альбом",
    description="Создает новый альбом, привязанный к текущему пользователю и артисту.",
    responses={
        422: {"description": "Ошибка валидации данных"},
    },
)
async def create_album(
    album_in: schemas.AlbumCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Проверяем, что артист принадлежит текущему пользователю
    result = await db.execute(select(Artist).where(Artist.id == album_in.artist_id, Artist.owner_id == current_user.id))
    artist = result.scalar_one_or_none()
    if not artist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден или вы не владелец")

    album = Album(
        name=album_in.name,
        release_year=album_in.release_year,
        artist_id=album_in.artist_id,
        owner_id=current_user.id,
    )
    db.add(album)
    await db.commit()
    await db.refresh(album)
    return album


@router.get(
    "/{album_id}",
    response_model=schemas.AlbumRead,
    summary="Получить альбом по ID",
    description="Возвращает альбом по идентификатору, если он принадлежит текущему пользователю.",
    responses={
        422: {"description": "Ошибка валидации данных"},
    },
)
async def get_album(
    album_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Album).where(Album.id == album_id, Album.owner_id == current_user.id))
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Альбом не найден")
    return album


@router.put(
    "/{album_id}",
    response_model=schemas.AlbumRead,
    summary="Полное обновление альбома",
    description="Полностью обновляет данные альбома (название, год выпуска).",
    responses={
        422: {"description": "Ошибка валидации данных"},
    },
)
async def update_album_put(
    album_id: int,
    album_in: schemas.AlbumCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Album).where(Album.id == album_id, Album.owner_id == current_user.id))
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Альбом не найден")

    # Проверяем, что артист принадлежит текущему пользователю
    result = await db.execute(select(Artist).where(Artist.id == album_in.artist_id, Artist.owner_id == current_user.id))
    artist = result.scalar_one_or_none()
    if not artist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден или вы не владелец")

    album.name = album_in.name
    album.release_year = album_in.release_year
    album.artist_id = album_in.artist_id

    db.add(album)
    await db.commit()
    await db.refresh(album)
    return album


@router.patch(
    "/{album_id}",
    response_model=schemas.AlbumRead,
    summary="Частичное обновление альбома",
    description="Частично обновляет данные альбома (любые из полей: название, год выпуска).",
    responses={
        422: {"description": "Ошибка валидации данных"},
    },
)
async def update_album_patch(
    album_id: int,
    album_in: schemas.AlbumUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Album).where(Album.id == album_id, Album.owner_id == current_user.id))
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Альбом не найден")

    # Проверяем, что артист принадлежит текущему пользователю, если он передан в обновлении
    if album_in.artist_id is not None:
        result = await db.execute(select(Artist).where(Artist.id == album_in.artist_id, Artist.owner_id == current_user.id))
        artist = result.scalar_one_or_none()
        if not artist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден или вы не владелец")

    update_data = album_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(album, field, value)

    db.add(album)
    await db.commit()
    await db.refresh(album)
    return album


@router.delete(
    "/{album_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить альбом",
    description="Удаляет альбом по ID, если он принадлежит текущему пользователю.",
    responses={
        422: {"description": "Ошибка валидации данных"},
    },
)
async def delete_album(
    album_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Album).where(Album.id == album_id, Album.owner_id == current_user.id))
    album = result.scalar_one_or_none()
    if not album:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Альбом не найден")

    await db.delete(album)
    await db.commit()
    return None