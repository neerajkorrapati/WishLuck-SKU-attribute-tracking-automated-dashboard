"""
config.py - Core Configuration & Pydantic Data Models
"""
import os
from typing import List, Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash"

class MediaItem(BaseModel):
    """Schema representing a single discovered creative asset."""
    url: str
    media_type: str = Field(description="'image' or 'video'")
    source_domain: str
    thumbnail: Optional[str] = None
    similarity_score: Optional[float] = None
    is_verified: bool = False

class SearchResult(BaseModel):
    """Schema representing the aggregated search results for an SKU."""
    seed_image_url: str
    total_found: int = 0
    discovered_urls: List[str] = []
    media_items: List[MediaItem] = []