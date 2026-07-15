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
