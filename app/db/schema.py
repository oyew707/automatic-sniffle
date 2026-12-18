"""
-------------------------------------------------------
Database Schema
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from dataclasses import dataclass
import operator
from pydantic import BaseModel
import uuid
from enum import Enum
from datetime import datetime
from sqlmodel import Field, SQLModel, Column, Float, String
from typing import Annotated, Any, Dict, Iterator, Optional
from sqlalchemy.dialects.postgresql import JSONB, ARRAY, UUID as PG_UUID

# Constants


class LikeType(str, Enum):
    """
    -------------------------------------------------------
    Enum for the type of like (song or playlist)
    -------------------------------------------------------
    Attributes:
       SONG - Represents a song like
       PLAYLIST - Represents a playlist like
    -------------------------------------------------------
    """

    SONG = "SONG"
    PLAYLIST = "PLAYLIST"


class SongMetadata(BaseModel):
    """
    -------------------------------------------------------
    Song metadata model for the database
    -------------------------------------------------------
    Attributes:
       duration - duration of the song in seconds (int)
       release_date - release date of the song (str YYYY-MM-DD)
       explicit - boolean indicating if the song has explicit content (bool)
       bpm - beats per minute of the song (int)
       key - key of the song (str)
       sampling_rate - sampling rate of the song (int)
       album - album of the song (str value of Playlist.Id : UUID)
       genres - genres of the song (list of str)
       cover_art - cover art of the song (str)
       lyrics - lyrics [text and timestamped texts] of the song (dict)
       description - description of the song (str)
       object_file - object file key of the song in object storage (str)
       generated_for_user_id - requesting Clerk user ID for AI-generated songs (str)
       generation_mood - mood/prompt used for AI song generation (str)
       generation_model - model identifier used for AI song generation (str)
    -------------------------------------------------------
    """

    duration: int = 0
    release_date: str = ""
    explicit: bool = False
    bpm: int = 0
    key: str = ""
    sampling_rate: int = 0
    album: Optional[str] = None
    genres: Optional[list[str]] = []
    cover_art: Optional[str] = None
    lyrics: Optional[dict] = None
    description: Optional[str] = None
    object_file: Optional[str] = None
    generated_for_user_id: Optional[str] = None
    generation_mood: Optional[str] = None
    generation_model: Optional[str] = None

    class Config:
        """
        -------------------------------------------------------
        Config model/helper class.
        -------------------------------------------------------
        """
        arbitrary_types_allowed = True


def normalize_lyrics(raw: Optional[dict]) -> Optional[dict]:
    """
    -------------------------------------------------------
    Normalizes lyrics payloads into canonical {text, chunks} shape.
    -------------------------------------------------------
    Parameters:
       raw - Raw lyrics dict containing 'chunks' or legacy 'timestamped' items
    Returns:
       normalized - Canonical lyrics dict or None when raw is None/empty
    -------------------------------------------------------
    """
    if not raw:
        return None

    raw_items = raw.get("chunks") or raw.get("timestamped") or []
    chunks = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        start_val = item.get("start") if item.get("start") is not None else item.get("time")
        start = float(start_val or 0.0)
        time_val = item.get("time") if item.get("time") is not None else start
        end_val = item.get("end") if item.get("end") is not None else start
        chunks.append(
            {
                "time": float(time_val),
                "start": start,
                "end": float(end_val),
                "text": str(item.get("text") or ""),
            }
        )

    return {
        "text": str(raw.get("text") or ""),
        "chunks": chunks,
    }


class Person(SQLModel):
    """
    -------------------------------------------------------
    User model for the database
    -------------------------------------------------------
    Attributes:
       person_id - unique identifier for the user (UUID)
       username - username of the user (str)
       name - name of the user (str)
       created_at - timestamp when the user was created (datetime)
       updated_at - timestamp when the user was last updated (datetime)
    -------------------------------------------------------
    """

    person_id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        primary_key=True,
        sa_type=PG_UUID(as_uuid=True),
    )
    username: str = Field(..., unique=True, index=True)
    name: str = Field(..., index=True)
    cover_art: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(
        default_factory=datetime.now, sa_column_kwargs={"onupdate": datetime.now}
    )


class User(Person, table=True):
    """
    -------------------------------------------------------
    User model for the database
    -------------------------------------------------------
    Attributes:
       email - email of the user (str)
    -------------------------------------------------------
    """

    __tablename__ = "users"
    __table_args__ = {"extend_existing": True}
    recently_played: Optional[list[list]] = Field(default=[], sa_column=Column(JSONB))
    user_id: str = Field(
        ..., sa_column=Column(String, unique=True)
    )


class Artist(Person, table=True):
    """
    -------------------------------------------------------
    Artist model for the database
    -------------------------------------------------------
    Attributes:
       is_band - boolean indicating if the artist is a band or solo artist (bool)
    -------------------------------------------------------
    """

    __tablename__ = "artists"
    __table_args__ = {"extend_existing": True}
    is_band: bool = Field(default=False)


class Song(SQLModel, table=True):
    """
    -------------------------------------------------------
    Song model for the database
    -------------------------------------------------------
    Attributes:
       song_id - unique identifier for the song (UUID)
       title - title of the song (str)
       artist_ids - list of unique identifiers for the artists (Artist.Id : UUID)
       meta - metadata of the song (SongMetadata)
       created_at - timestamp when the song was created (datetime)
       updated_at - timestamp when the song was last updated (datetime)
    -------------------------------------------------------
    """

    __tablename__ = "songs"
    __table_args__ = {"extend_existing": True}
    song_id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        sa_column=Column(PG_UUID(as_uuid=True), primary_key=True),
    )
    title: str = Field(..., index=True)
    artist_ids: list[uuid.UUID] = Field(
        ..., sa_column=Column(ARRAY(PG_UUID(as_uuid=True)))
    )
    meta: SongMetadata = Field(default=None, sa_column=Column(JSONB))
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(
        default_factory=datetime.now, sa_column_kwargs={"onupdate": datetime.now}
    )


class Playlist(SQLModel, table=True):
    """
    -------------------------------------------------------
    Playlist/Album model for the database
    -------------------------------------------------------
    Attributes:
       playlist_id - unique identifier for the playlist (UUID)
       name - name of the playlist (str)
       description - description of the playlist (str)
       user_ids - list of unique identifiers for the users who created the playlist (List[UUID])
       cover_art - cover art of the playlist (str)
       is_album - boolean indicating if the playlist is an album or a regular playlist (bool)
       created_at - timestamp when the playlist was created (datetime)
       updated_at - timestamp when the playlist was last updated (datetime)
       public - boolean indicating if the playlist is public or private (bool)
    -------------------------------------------------------
    """

    __tablename__ = "playlists"
    __table_args__ = {"extend_existing": True}
    playlist_id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        sa_column=Column(PG_UUID(as_uuid=True), primary_key=True),
    )
    name: str = Field(..., index=True)
    description: Optional[str] = None
    user_ids: list[str] = Field(
        ..., sa_column=Column(ARRAY(String))
    )
    # song_ids: list[uuid.UUID] = Field(default=[], sa_column=Column(ARRAY(PG_UUID(as_uuid=True))))
    cover_art: Optional[str] = None
    is_album: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(
        default_factory=datetime.now, sa_column_kwargs={"onupdate": datetime.now}
    )
    public: bool = Field(default=True)


class Embed(SQLModel, table=True):
    """
    -------------------------------------------------------
    Embedding model for the database
    -------------------------------------------------------
    Attributes:
       song_id - unique identifier for the song associated with the embedding (UUID)
       model - name of the model used to generate the embedding (str)
       vector - embedding vector (list of floats)
       created_at - timestamp when the embedding was created (datetime)
       updated_at - timestamp when the embedding was last updated (datetime)
    -------------------------------------------------------
    """

    __tablename__ = "embeddings"
    __table_args__ = {"extend_existing": True}
    song_id: uuid.UUID = Field(
        ..., sa_column=Column(PG_UUID(as_uuid=True), primary_key=True)
    )
    model: str = Field(..., index=True, primary_key=True)
    vector: list[float] = Field(..., sa_column=Column(ARRAY(Float)))


class PlaylistSong(SQLModel, table=True):
    """
    -------------------------------------------------------
    PlaylistSong model for the database
    -------------------------------------------------------
    Attributes:
       playlist_id - unique identifier for the playlist (UUID)
       song_id - unique identifier for the song (UUID)
       added_at - timestamp when the song was added to the playlist (datetime)
       position - lexicographically sortable position of the song in the playlist (str)
    -------------------------------------------------------
    """

    __tablename__ = "playlist_songs"
    __table_args__ = {"extend_existing": True}
    playlist_id: uuid.UUID = Field(
        ..., sa_column=Column(PG_UUID(as_uuid=True), primary_key=True)
    )
    song_id: uuid.UUID = Field(
        ..., sa_column=Column(PG_UUID(as_uuid=True), primary_key=True)
    )
    added_at: datetime = Field(default_factory=datetime.now)
    position: str = Field(default=None)


class UserLike(SQLModel, table=True):
    """
    -------------------------------------------------------
    UserLike model for the database
    -------------------------------------------------------
    Attributes:
       user_id - unique identifier for the user (string)
       target_id - unique identifier for the liked item (UUID)
       target_type - type of the liked item (LikeType)
       created_at - timestamp when the like was created (datetime)
    -------------------------------------------------------
    """

    __tablename__ = "user_likes"
    __table_args__ = {"extend_existing": True}
    user_id: str = Field(
        ..., sa_column=Column(String, primary_key=True)
    )
    target_id: uuid.UUID = Field(
        ..., sa_column=Column(PG_UUID(as_uuid=True), primary_key=True)
    )
    target_type: LikeType = Field(..., primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now)


class UserListens(SQLModel, table=True):
    """
    -------------------------------------------------------
    UserListens model for the database
    -------------------------------------------------------
    Attributes:
       user_id - unique identifier for the user (string)
       target_id - unique identifier for the listened item (UUID)
       target_type - type of the listened item (LikeType)
       listen_count - number of times the song was listened to (int)
    -------------------------------------------------------
    """

    __tablename__ = "user_listens"
    __table_args__ = {"extend_existing": True}
    user_id: str = Field(
        ..., sa_column=Column(String, primary_key=True)
    )
    target_id: uuid.UUID = Field(
        ..., sa_column=Column(PG_UUID(as_uuid=True), primary_key=True)
    )
    target_type: LikeType = Field(..., primary_key=True)
    listen_count: Annotated[int, operator.add] = Field(default=1)


class InvalidRangeError(ValueError):
    """
    -------------------------------------------------------
    Raised when an HTTP Range header cannot be parsed or satisfied.
    -------------------------------------------------------
    """


@dataclass
class AudioStreamResult:
    """
    -------------------------------------------------------
    Metadata and byte-chunk iterator for streaming an audio object from S3.
    -------------------------------------------------------
    """

    chunks: Iterator[bytes]
    media_type: str
    content_length: int
    total_size: int
    start: int
    end: int
    is_partial: bool
    filename: str


def meta_to_dict(meta: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Normalize a SongMetadata model, dictionary, or None into a plain dict copy.
    -------------------------------------------------------
    Parameters:
       meta - metadata model or dictionary (Any)
    Returns:
       result - plain dictionary copy of metadata fields (dict[str, Any])
    -------------------------------------------------------
    """
    if meta is None:
        return {}
    if isinstance(meta, dict):
        return dict(meta)
    if hasattr(meta, "model_dump"):
        return meta.model_dump()
    return dict(meta)


def has_valid_embedding(audio_embedding: Optional[list[float]]) -> bool:
    """
    -------------------------------------------------------
    Return True when an embedding vector is present, non-empty, and non-zero.
    -------------------------------------------------------
    Parameters:
       audio_embedding - audio embedding vector (Optional[list[float]])
    Returns:
       result - True if embedding has at least one non-zero value (bool)
    -------------------------------------------------------
    """
    return (
        audio_embedding is not None
        and len(audio_embedding) > 0
        and any(v != 0 for v in audio_embedding)
    )
