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

# Constants



class RecommendationsRequest(BaseModel):
    """
    -------------------------------------------------------
    Schema for the request to the recommendations endpoint
    -------------------------------------------------------
    Attributes:
       user_id - The ID of the user for whom recommendations are being generated (int)
       num_recommendations - The number of recommendations to generate (int)
    -------------------------------------------------------
    """
    user_id: int
    num_recommendations: int
    
class RecommendationsResponse(BaseModel):
      """
      -------------------------------------------------------
      Schema for the response of the recommendations endpoint
      -------------------------------------------------------
      Attributes:
         recommendations - A list of recommended song IDs (list of int)
         algorithm - The name of the recommendation algorithm used (str)
      -------------------------------------------------------
      """
      recommendations: list[int]
      algorithm: str
