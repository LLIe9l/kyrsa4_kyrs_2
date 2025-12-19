from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas
from app.auth_utils import get_current_user
from app.database import get_db
from app.models import Artist, Playlist, User

router = APIRouter()


@router.post(
    "/",
    response_model=schemas.PlaylistRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать плейлист",
    description="Создает новый плейлист для артиста или как общий плейлист пользователя.",
)
async def create_playlist(
    playlist_in: schemas.PlaylistCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if playlist_in.artist_id is not None:
        result = await db.execute(select(Artist).where(Artist.id == playlist_in.artist_id, Artist.owner_id == current_user.id))
        artist = result.scalar_one_or_none()
        if not artist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден или вы не владелец")

    playlist = Playlist(
        name=playlist_in.name, 
        artist_id=playlist_in.artist_id, 
        owner_id=current_user.id
    )
    db.add(playlist)
    await db.commit()
    await db.refresh(playlist)
    return playlist


@router.get(
    "/",
    response_model=List[schemas.PlaylistRead],
    summary="Список плейлистов текущего пользователя",
    description="Возвращает все плейлисты, созданные текущим пользователем.",
)
async def list_playlists(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Playlist).where(Playlist.owner_id == current_user.id))
    playlists = result.scalars().all()
    return playlists


@router.get(
    "/{playlist_id}",
    response_model=schemas.PlaylistRead,
    summary="Получить плейлист по ID",
    description="Возвращает плейлист по идентификатору, если он принадлежит текущему пользователю.",
)
async def get_playlist(
    playlist_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Playlist).where(Playlist.id == playlist_id, Playlist.owner_id == current_user.id))
    playlist = result.scalar_one_or_none()
    if not playlist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Плейлист не найден")
    return playlist


@router.put(
    "/{playlist_id}",
    response_model=schemas.PlaylistRead,
    summary="Полное обновление плейлиста",
    description="Полностью обновляет данные плейлиста.",
)
async def update_playlist_put(
    playlist_id: int,
    playlist_in: schemas.PlaylistCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Playlist).where(Playlist.id == playlist_id, Playlist.owner_id == current_user.id))
    playlist = result.scalar_one_or_none()
    if not playlist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Плейлист не найден")

    # Проверка, что артист принадлежит пользователю
    if playlist_in.artist_id is not None:
        result = await db.execute(select(Artist).where(Artist.id == playlist_in.artist_id, Artist.owner_id == current_user.id))
        artist = result.scalar_one_or_none()
        if not artist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден или вы не владелец")

    playlist.name = playlist_in.name
    playlist.artist_id = playlist_in.artist_id

    db.add(playlist)
    await db.commit()
    await db.refresh(playlist)
    return playlist


@router.patch(
    "/{playlist_id}",
    response_model=schemas.PlaylistRead,
    summary="Частичное обновление плейлиста",
    description="Частично обновляет данные плейлиста (любые из полей: название, артист).",
)
async def update_playlist_patch(
    playlist_id: int,
    playlist_in: schemas.PlaylistUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Playlist).where(Playlist.id == playlist_id, Playlist.owner_id == current_user.id))
    playlist = result.scalar_one_or_none()
    if not playlist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Плейлист не найден")

    if playlist_in.artist_id is not None:
        result = await db.execute(select(Artist).where(Artist.id == playlist_in.artist_id, Artist.owner_id == current_user.id))
        artist = result.scalar_one_or_none()
        if not artist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Артист не найден или вы не владелец")

    update_data = playlist_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(playlist, field, value)

    db.add(playlist)
    await db.commit()
    await db.refresh(playlist)
    return playlist


@router.delete(
    "/{playlist_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить плейлист",
    description="Удаляет плейлист по ID, если он принадлежит текущему пользователю.",
)
async def delete_playlist(
    playlist_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Playlist).where(Playlist.id == playlist_id, Playlist.owner_id == current_user.id))
    playlist = result.scalar_one_or_none()
    if not playlist:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Плейлист не найден")

    await db.delete(playlist)
    await db.commit()
    return None