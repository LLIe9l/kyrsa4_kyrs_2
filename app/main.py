from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import artists, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Инициализация БД при старте приложения
    await init_db()
    yield


app = FastAPI(
    title="Personal Music Collection API",
    description="API для управления персональной музыкальной коллекцией: артисты, альбомы, плейлисты.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/", summary="Проверка работоспособности", description="Базовый корневой эндпоинт для проверки работы API.")
async def root():
    return {"message": "Music Collection API is running"}


app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(artists.router, prefix="/artists", tags=["artists"])


