"""
-------------------------------------------------------
Requests Input and Output Schema
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""
# Imports
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

# Constants


class RecommendationsRequest(BaseModel):
    """
    -------------------------------------------------------
    Schema for the request to the recommendations endpoint
    -------------------------------------------------------
    Attributes:
       song_ids - The IDs of the songs for which to generate recommendations (List[str])
       num_recommendations - The number of recommendations to generate (int)
    -------------------------------------------------------
    """
    song_ids: List[str]
    num_recommendations: int
    
class RecommendationsResponse(BaseModel):
      """
      -------------------------------------------------------
      Schema for the response of the recommendations endpoint
      -------------------------------------------------------
      Attributes:
         recommendations - A list of recommended song IDs (list of str)
         algorithm - The name of the recommendation algorithm used (str)
      -------------------------------------------------------
      """
      recommendations: list[str]
      algorithm: str

class CreatePlaylistRequest(BaseModel):
      """
      -------------------------------------------------------
      Schema for the request to create a new playlist
      -------------------------------------------------------
      Attributes:
         user_ids - The ID of the user owning the playlist (list[UUID])
         playlist_name - The name of the new playlist (str)
         description - A description of the new playlist (str, optional)
         is_public - A boolean indicating if the playlist is public (bool, optional)
      -------------------------------------------------------
      """
      user_ids: list[UUID]
      playlist_name: str
      description: str | None = None
      is_public: bool | None = True
      
class AddSongToPlaylistRequest(BaseModel):
      """
      -------------------------------------------------------
      Schema for the request to add a song to a playlist
      -------------------------------------------------------
      Attributes:
         playlist_id - The ID of the playlist to which the song will be added (UUID)
         song_id - The ID of the song to be added (UUID)
         position - The position at which to insert the song in the playlist (str, optional)
      -------------------------------------------------------
      """
      song_id: UUID
      position: str | None = None
   
class MoveSongInPlaylistRequest(BaseModel):
      """
      -------------------------------------------------------
      Schema for the request to move a song within a playlist
      -------------------------------------------------------
      Attributes:
         playlist_id - The ID of the playlist in which the song will be moved (UUID)
         song_id - The ID of the song to be moved (UUID)
         before_song_id - The ID of the song that should come after the moved song (UUID, optional)
         after_song_id - The ID of the song that should come before the moved song (UUID, optional)
      -------------------------------------------------------
      """
      song_id: UUID
      before_song_id: UUID | None = None
      after_song_id: UUID | None = None

class UpdatePlaylistRequest(BaseModel):
      """
      -------------------------------------------------------
      Schema for the request to update a playlist's details
      -------------------------------------------------------
      Attributes:
         playlist_id - The ID of the playlist to be updated (UUID)
         name - The new name for the playlist (str, optional)
         description - The new description for the playlist (str, optional)
         is_public - A boolean indicating if the playlist should be public (bool, optional)  
      -------------------------------------------------------
      """
      name: str | None = None
      description: str | None = None
      is_public: bool | None = None


class GenerateSongRequest(BaseModel):
    """
    -------------------------------------------------------
    Schema for requesting on-demand AI song generation by mood.
    -------------------------------------------------------
    """

    mood: str = Field(..., min_length=1, max_length=500)
    duration_seconds: Optional[int] = Field(default=None, ge=5, le=180)

    @field_validator("mood", mode="before")
    @classmethod
    def _strip_mood(cls, value: Any) -> Any:
        """
        -------------------------------------------------------
        Strip mood helper.
        -------------------------------------------------------
        Parameters:
           value - input string to inspect (Any)
        Returns:
           result - returned value (Any)
        -------------------------------------------------------
        """
        if isinstance(value, str):
            return value.strip()
        return value


class GenerateSongResponse(BaseModel):
    """
    -------------------------------------------------------
    Schema for the 202 Accepted response when AI song generation is queued.
    -------------------------------------------------------
    """

    job_id: str
    status: str
    mood: str
    duration_seconds: Optional[int] = None
    created_at: Optional[str] = None


class GeneratedJobEntry(BaseModel):
    """
    -------------------------------------------------------
    Schema for a user's queued, processing, or failed AI generation job.
    -------------------------------------------------------
    """

    job_id: str
    status: str
    mood: str = ""
    duration_seconds: Optional[int] = None
    error: Optional[str] = None
    created_at: Optional[str] = None


class GeneratedFeedResponse(BaseModel):
    """
    -------------------------------------------------------
    Schema for a user's AI-generated songs and active/failed generation jobs.
    -------------------------------------------------------
    """

    songs: list[dict[str, Any]]
    jobs: list[GeneratedJobEntry]
    limit: int = 20
    remaining: int = 20


class AdminUpdateSongRequest(BaseModel):
    """
    -------------------------------------------------------
    Schema for admin updates to song title, artists, or metadata.
    -------------------------------------------------------
    """

    title: Optional[str] = None
    artist_ids: Optional[list[UUID]] = None
    genres: Optional[list[str]] = None
    bpm: Optional[int] = None
    key: Optional[str] = None
    duration: Optional[int] = None
    sampling_rate: Optional[int] = None
    release_date: Optional[str] = None
    explicit: Optional[bool] = None
    description: Optional[str] = None
    cover_art: Optional[str] = None
    lyrics: Optional[dict[str, Any]] = None
    album: Optional[str] = None


class AdminRequeueRequest(BaseModel):
    """
    -------------------------------------------------------
    Schema for admin requests to enqueue specific enrichment or cover tasks.
    -------------------------------------------------------
    """

    tasks: Optional[list[str]] = None
    mood: Optional[str] = None
