from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app import schemas
from app.auth_utils import get_current_user
from app.database import get_db
from app.models import Artist, User


router = APIRouter()


@router.get(
    "/",
    response_model=List[schemas.ArtistRead],
    summary="Список артистов текущего пользователя",
    description="Возвращает всех артистов, созданных текущим аутентифицированным пользователем.",
)
async def list_artists(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query: Select[tuple[Artist]] = select(Artist).where(Artist.owner_id == current_user.id).options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    result = await db.execute(query)
    artists = result.scalars().unique().all()
    return artists


@router.post(
    "/",
    response_model=schemas.ArtistRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать артиста",
    description="Создает нового артиста, привязанного к текущему пользователю.",
)
async def create_artist(
    artist_in: schemas.ArtistCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    artist = Artist(
        name=artist_in.name,
        genre=artist_in.genre,
        description=artist_in.description,
        owner_id=current_user.id,
    )
    db.add(artist)
    await db.commit()
    await db.refresh(artist)
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist.id)
        .options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    )
    artist = result.scalar_one()
    return artist


@router.get(
    "/{artist_id}",
    response_model=schemas.ArtistRead,
    summary="Получить артиста по ID",
    description="Возвращает артиста по идентификатору, если он принадлежит текущему пользователю.",
)
async def get_artist(
    artist_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist_id, Artist.owner_id == current_user.id)
        .options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    )
    artist = result.scalar_one_or_none()
    if not artist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден")
    return artist


@router.put(
    "/{artist_id}",
    response_model=schemas.ArtistRead,
    summary="Полное обновление артиста",
    description="Полностью обновляет данные артиста (имя, жанр, описание).",
)
async def update_artist_put(
    artist_id: int,
    artist_in: schemas.ArtistCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist_id, Artist.owner_id == current_user.id)
        .options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    )
    artist = result.scalar_one_or_none()
    if not artist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден")

    artist.name = artist_in.name
    artist.genre = artist_in.genre
    artist.description = artist_in.description

    db.add(artist)
    await db.commit()
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist.id)
        .options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    )
    artist = result.scalar_one()
    return artist


@router.patch(
    "/{artist_id}",
    response_model=schemas.ArtistRead,
    summary="Частичное обновление артиста",
    description="Частично обновляет данные артиста (любые из полей: имя, жанр, описание).",
)
async def update_artist_patch(
    artist_id: int,
    artist_in: schemas.ArtistUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist_id, Artist.owner_id == current_user.id)
        .options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    )
    artist = result.scalar_one_or_none()
    if not artist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден")

    update_data = artist_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(artist, field, value)

    db.add(artist)
    await db.commit()
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist.id)
        .options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    )
    artist = result.scalar_one()
    return artist


@router.delete(
    "/{artist_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить артиста",
    description="Удаляет артиста по ID, если он принадлежит текущему пользователю.",
)
async def delete_artist(
    artist_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Artist).where(Artist.id == artist_id, Artist.owner_id == current_user.id))
    artist = result.scalar_one_or_none()
    if not artist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден")

    await db.delete(artist)
    await db.commit()
    return None


