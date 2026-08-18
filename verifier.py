"""
verifier.py - ImageHash Deduplication & Gemini Vision Quality Gate
"""
import io
import logging
from typing import List, Tuple
import requests
from PIL import Image
import imagehash
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL, MediaItem

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("VerifierEngine")

class VisualVerifier:
    def __init__(self, api_key: str = GEMINI_API_KEY, model_name: str = GEMINI_MODEL):
        if not api_key:
            raise ValueError("GEMINI_API_KEY is missing. Check your .env file.")
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

    def download_image_bytes(self, image_url: str) -> bytes:
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.warning(f"Could not fetch image at {image_url}: {e}")
            return b""

    def deduplicate_media(self, items: List[MediaItem], threshold: int = 5) -> List[MediaItem]:
        unique_items = []
        seen_hashes = []
        for item in items:
            if item.media_type != "image":
                unique_items.append(item)
                continue

            img_bytes = self.download_image_bytes(item.url)
            if not img_bytes:
                continue

            try:
                img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
                current_hash = imagehash.phash(img)
                if not any(current_hash - h <= threshold for h in seen_hashes):
                    seen_hashes.append(current_hash)
                    unique_items.append(item)
            except Exception:
                continue
        return unique_items

    def verify_product_match(self, seed_image_bytes: bytes, candidate_image_bytes: bytes) -> Tuple[bool, str]:
        prompt = (
            "You are an e-commerce verification specialist. Look at the reference product (Image 1) "
            "and candidate creative (Image 2). Does Image 2 contain the exact same physical product model/SKU? "
            "Respond strictly in this format: MATCH: [YES/NO] | REASON: [1 sentence summary]"
        )

        try:
            part1 = types.Part.from_bytes(data=seed_image_bytes, mime_type="image/jpeg")
            part2 = types.Part.from_bytes(data=candidate_image_bytes, mime_type="image/jpeg")

            response = self.client.models.generate_content(
                model=self.model_name,
                contents=[part1, part2, prompt]
            )
            output = response.text.strip()
            return "MATCH: YES" in output.upper(), output
        except Exception as e:
            logger.error(f"Gemini verification call failed: {e}")
            return False, str(e)