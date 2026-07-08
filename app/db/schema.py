"""
-------------------------------------------------------
Database Schema 
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import os
import json
from pydantic import BaseModel
import uuid
from datetime import datetime, date
from sqlmodel import Field, SQLModel, Column
from typing import Optional, TypedDict, List
from sqlalchemy.dialects.postgresql import JSONB, ARRAY, UUID as PG_UUID



# Constants

class SongMetadata(BaseModel):
   """
   -------------------------------------------------------
   Song metadata model for the database
   -------------------------------------------------------
   Attributes:
      duration - duration of the song in seconds (int)
      release_date - release date of the song (date)
      explicit - boolean indicating if the song has explicit content (bool)
      bpm - beats per minute of the song (int)
      key - key of the song (str)
      sampling_rate - sampling rate of the song (int)
      album - album of the song (Playlist.Id : UUID)
      genres - genres of the song (list of str)
      cover_art - cover art of the song (str)
      lyrics - lyrics [text and timestamped texts] of the song (dict) 

   -------------------------------------------------------
   """
   duration: int
   release_date: date
   explicit: bool 
   bpm: int
   key: str
   sampling_rate: int
   album: Optional[uuid.UUID] = None
   genres: Optional[list[str]] = []
   cover_art: Optional[str] = None
   lyrics: Optional[dict] = None
   class Config:
       arbitrary_types_allowed = True
   

class Person(SQLModel):
   """
   -------------------------------------------------------
   User model for the database
   -------------------------------------------------------
   Attributes:
      id - unique identifier for the user (UUID)
      username - username of the user (str)
      name - name of the user (str)
      created_at - timestamp when the user was created (datetime)
      updated_at - timestamp when the user was last updated (datetime)
   -------------------------------------------------------
   """
   id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column=Column(PG_UUID(as_uuid=True)))
   username: str = Field(..., unique=True, index=True)
   name: str = Field(..., index=True)
   created_at: datetime = Field(default_factory=datetime.now)
   updated_at: datetime = Field(default_factory=datetime.now, sa_column_kwargs={"onupdate": datetime.now})
    
    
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
   email: str = Field(..., unique=True, index=True)
   recently_played: Optional[list[uuid.UUID]] = Field(default=[], sa_column=Column(ARRAY(PG_UUID(as_uuid=True))))

class Artist(Person, table=True):
   """
   -------------------------------------------------------
   Artist model for the database
   -------------------------------------------------------
   Attributes:

   -------------------------------------------------------
   """
   __tablename__ = "artists"


class Song(SQLModel, table=True):
   """
   -------------------------------------------------------
   Song model for the database
   -------------------------------------------------------
   Attributes:
      id - unique identifier for the song (UUID)
      title - title of the song (str)
      artist_ids - list of unique identifiers for the artists (Artist.Id : UUID)

      created_at - timestamp when the song was created (datetime)
      updated_at - timestamp when the song was last updated (datetime)
   -------------------------------------------------------
   """
   __tablename__ = "songs"
   id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column=Column(PG_UUID(as_uuid=True)))
   title: str = Field(..., index=True)
   artist_ids: list[uuid.UUID] = Field(..., sa_column=Column(ARRAY(PG_UUID(as_uuid=True))))
   metadata: SongMetadata = Field(default=None, sa_column=Column(JSONB))
   created_at: datetime = Field(default_factory=datetime.now)
   updated_at: datetime = Field(default_factory=datetime.now, sa_column_kwargs={"onupdate": datetime.now})
   
class Playlist(SQLModel, table=True):
   """
   -------------------------------------------------------
   Playlist/Album model for the database
   -------------------------------------------------------
   Attributes:
      id - unique identifier for the playlist (UUID)
      name - name of the playlist (str)
      description - description of the playlist (str)
      user_id - unique identifier for the user who created the playlist (UUID)
      # song_ids - list of unique identifiers for the songs in the playlist (list of UUIDs)
      created_at - timestamp when the playlist was created (datetime)
      updated_at - timestamp when the playlist was last updated (datetime)
      public - boolean indicating if the playlist is public or private (bool)
   -------------------------------------------------------
   """
   __tablename__ = "playlists"
   id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True, sa_column=Column(PG_UUID(as_uuid=True)))
   name: str = Field(..., index=True)
   user_id: uuid.UUID = Field(..., sa_column=Column(PG_UUID(as_uuid=True)))
   # song_ids: list[uuid.UUID] = Field(default=[], sa_column=Column(ARRAY(PG_UUID(as_uuid=True))))
   created_at: datetime = Field(default_factory=datetime.now)
   updated_at: datetime = Field(default_factory=datetime.now, sa_column_kwargs={"onupdate": datetime.now})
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
   song_id: uuid.UUID = Field(..., sa_column=Column(PG_UUID(as_uuid=True)))
   model: str = Field(..., index=True)
   vector: list[float] = Field(..., sa_column=Column(ARRAY(float)))   

