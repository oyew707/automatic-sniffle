"""
-------------------------------------------------------
Requests Input and Output Schema
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
from pydantic import BaseModel
from typing import List
from uuid import UUID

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