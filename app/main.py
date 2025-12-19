from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import albums, artists, auth, playlists, web

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(
    title="Personal Music Collection API",
    description="API для управления персональной музыкальной коллекцией: артисты, альбомы, плейлисты.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(web.router, tags=["web"])

@app.get("/api/health", summary="Проверка работоспособности", description="Базовый эндпоинт для проверки работы API.")
async def health_check():
    return {"message": "Music Collection API is running"}

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(artists.router, prefix="/api/artists", tags=["artists"])
app.include_router(albums.router, prefix="/api/albums", tags=["albums"])
app.include_router(playlists.router, prefix="/api/playlists", tags=["playlists"])


