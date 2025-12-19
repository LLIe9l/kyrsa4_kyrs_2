from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[EmailStr] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=72)


class UserRead(UserBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None


class ArtistBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    genre: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None


class ArtistCreate(ArtistBase):
    pass


class ArtistUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    genre: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None


class PlaylistBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    artist_id: int | None = Field(None)


class PlaylistCreate(PlaylistBase):
    pass


class PlaylistUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    artist_id: Optional[int] = None


class PlaylistRead(PlaylistBase):
    id: int
    artist_id: int | None
    owner_id: int

    class Config:
        from_attributes = True


class AlbumBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    release_year: Optional[int] = Field(None, ge=1900, le=2100)
    artist_id: int


class AlbumCreate(AlbumBase):
    pass


class AlbumUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    release_year: Optional[int] = Field(None, ge=1900, le=2100)
    artist_id: Optional[int] = None


class AlbumRead(AlbumBase):
    id: int
    owner_id: int

    class Config:
        from_attributes = True


class ArtistRead(ArtistBase):
    id: int
    owner_id: int
    albums: list[AlbumRead] = []
    playlists: list[PlaylistRead] = []

    class Config:
        from_attributes = True


