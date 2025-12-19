from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth_utils import (
    authenticate_user,
    create_access_token,
    get_current_user_from_cookie,
    get_password_hash,
)
from app.database import get_db
from app.models import Album, Artist, Playlist, User

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request, db: AsyncSession = Depends(get_db)):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    
    query = select(Artist).where(Artist.owner_id == current_user.id).options(selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums))
    result = await db.execute(query)
    artists = result.scalars().unique().all()
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "artists": artists,
            "current_user": current_user,
        }
    )


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@router.post("/register")
async def register_user_web(
    username: str = Form(...),
    email: Optional[str] = Form(None),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.username == username))
    existing = result.scalar_one_or_none()
    if existing:
        return RedirectResponse("/register?error=user_exists", status_code=status.HTTP_302_FOUND)
    
    db_user = User(
        username=username,
        email=email or None,
        hashed_password=get_password_hash(password),
    )
    db.add(db_user)
    await db.commit()
    
    access_token_expires = timedelta(minutes=60)
    access_token = create_access_token(data={"sub": username}, expires_delta=access_token_expires)
    
    response = RedirectResponse("/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    return response


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@router.post("/login")
async def login_web(
    username: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    user = await authenticate_user(db, username, password)
    if not user:
        return RedirectResponse("/login?error=invalid_credentials", status_code=status.HTTP_302_FOUND)
    
    access_token_expires = timedelta(minutes=60)
    access_token = create_access_token(data={"sub": user.username}, expires_delta=access_token_expires)
    
    response = RedirectResponse("/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    return response


@router.get("/logout")
async def logout():
    response = RedirectResponse("/", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")
    return response


@router.post("/delete-artist/{artist_id}")
async def delete_artist_web(
    artist_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    
    result = await db.execute(select(Artist).where(Artist.id == artist_id, Artist.owner_id == current_user.id))
    artist = result.scalar_one_or_none()
    
    if not artist:
        return RedirectResponse("/profile?error=artist_not_found", status_code=status.HTTP_302_FOUND)
    
    await db.delete(artist)
    await db.commit()
    
    return RedirectResponse("/profile?success=artist_deleted", status_code=status.HTTP_302_FOUND)


@router.get("/add-artist", response_class=HTMLResponse)
async def add_artist_page(request: Request, db: AsyncSession = Depends(get_db)):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    return templates.TemplateResponse("add-artist.html", {"request": request, "current_user": current_user})

@router.post("/add-artist")
async def add_artist_web(
    request: Request,
    name: str = Form(...),
    genre: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    playlists: list[str] = Form([]),
    albums: list[str] = Form([]),
    release_years: list[str] = Form([]),
    db: AsyncSession = Depends(get_db),
):

    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    
    artist = Artist(
        name=name,
        genre=genre,
        description=description,
        owner_id=current_user.id,
    )
    db.add(artist)
    await db.commit()
    await db.refresh(artist)
    
    if playlists:
        for playlist_name in playlists:
            playlist_name = playlist_name.strip()
            if playlist_name:  
                playlist = Playlist(name=playlist_name, artist_id=artist.id, owner_id=current_user.id)
                db.add(playlist)
    
    if albums:
        for i, album_name in enumerate(albums):
            album_name = album_name.strip()
            if album_name:  
                release_year = None
                if i < len(release_years) and release_years[i].strip():
                    try:
                        release_year = int(release_years[i].strip())
                    except ValueError:
                        pass
                album = Album(name=album_name, artist_id=artist.id, owner_id=current_user.id, release_year=release_year)
                db.add(album)
    
    await db.commit()

    return RedirectResponse("/?success=artist_added", status_code=status.HTTP_302_FOUND)


@router.get("/edit-artist/{artist_id}", response_class=HTMLResponse)
async def edit_artist_page(
    artist_id: int,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist_id, Artist.owner_id == current_user.id)
        .options(selectinload(Artist.albums), selectinload(Artist.playlists))
    )
    artist = result.scalar_one_or_none()
    
    if not artist:
        return RedirectResponse("/profile?error=artist_not_found", status_code=status.HTTP_302_FOUND)
    
    return templates.TemplateResponse(
        "edit-artist.html",
        {
            "request": request,
            "current_user": current_user,
            "artist": artist,
        }
    )


@router.post("/edit-artist/{artist_id}")
async def edit_artist_web(
    artist_id: int,
    request: Request,
    name: str = Form(...),
    genre: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    playlists: list[str] = Form([]),
    albums: list[str] = Form([]),
    release_years: list[str] = Form([]),
    db: AsyncSession = Depends(get_db),
):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    
    result = await db.execute(
        select(Artist)
        .where(Artist.id == artist_id, Artist.owner_id == current_user.id)
        .options(selectinload(Artist.albums), selectinload(Artist.playlists))
    )
    artist = result.scalar_one_or_none()
    
    if not artist:
        return RedirectResponse("/profile?error=artist_not_found", status_code=status.HTTP_302_FOUND)
    
    # Обновляем данные артиста
    artist.name = name
    artist.genre = genre or None
    artist.description = description or None
    
    # Удаляем старые альбомы и плейлисты
    for album in artist.albums:
        await db.delete(album)
    for playlist in artist.playlists:
        await db.delete(playlist)
    
    # Добавляем новые плейлисты
    if playlists:
        for playlist_name in playlists:
            playlist_name = playlist_name.strip()
            if playlist_name:
                playlist = Playlist(name=playlist_name, artist_id=artist.id, owner_id=current_user.id)
                db.add(playlist)
    
    # Добавляем новые альбомы
    if albums:
        for i, album_name in enumerate(albums):
            album_name = album_name.strip()
            if album_name:
                release_year = None
                if i < len(release_years) and release_years[i].strip():
                    try:
                        release_year = int(release_years[i].strip())
                    except ValueError:
                        pass
                album = Album(name=album_name, artist_id=artist.id, owner_id=current_user.id, release_year=release_year)
                db.add(album)
    
    db.add(artist)
    await db.commit()
    
    return RedirectResponse("/profile?success=artist_updated", status_code=status.HTTP_302_FOUND)


@router.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request, db: AsyncSession = Depends(get_db)):
    current_user = await get_current_user_from_cookie(request, db)
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    
    query = select(Artist).where(Artist.owner_id == current_user.id).options(
        selectinload(Artist.owner), selectinload(Artist.playlists), selectinload(Artist.albums)
    )
    result = await db.execute(query)
    artists = result.scalars().unique().all()
    
    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "current_user": current_user,
            "artists": artists,
        }
    )
