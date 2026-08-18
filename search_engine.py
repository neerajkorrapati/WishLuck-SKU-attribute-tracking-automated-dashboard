"""
search_engine.py - Google Lens Reverse Visual Discovery via SerpApi
"""
import logging
import requests
from config import SERPAPI_KEY, SearchResult

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SearchEngine")

class ReverseImageSearchEngine:
    def __init__(self, api_key: str = SERPAPI_KEY):
        if not api_key:
            raise ValueError("SERPAPI_KEY is missing. Check your .env file.")
        self.api_key = api_key
        self.endpoint = "https://serpapi.com/search"

    def search_by_image_url(self, seed_image_url: str, country: str = "us") -> SearchResult:
        logger.info(f"Initiating Google Lens search for seed: {seed_image_url}")
        params = {
            "engine": "google_lens",
            "url": seed_image_url,
            "api_key": self.api_key,
            "country": country,
            "no_cache": "true"
        }

        try:
            response = requests.get(self.endpoint, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()

            discovered_links = set()
            for match in data.get("visual_matches", []):
                link = match.get("link")
                if link:
                    discovered_links.add(link)

            for match in data.get("exact_matches", []):
                link = match.get("link")
                if link:
                    discovered_links.add(link)

            links = list(discovered_links)
            logger.info(f"Discovery complete. Found {len(links)} candidate web pages.")
            return SearchResult(
                seed_image_url=seed_image_url,
                total_found=len(links),
                discovered_urls=links
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"Search request failed: {e}")
            return SearchResult(seed_image_url=seed_image_url, total_found=0, discovered_urls=[])