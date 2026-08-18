"""
media_extractor.py - Playwright DOM Scraping + yt-dlp Video Ingestion
"""
import os
import logging
from typing import List
from urllib.parse import urlparse
import yt_dlp
from playwright.sync_api import sync_playwright
from config import MediaItem

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MediaExtractor")

VIDEO_DOMAINS = ["instagram.com", "tiktok.com", "youtube.com", "facebook.com", "pin.it", "pinterest.com"]

class MediaExtractor:
    def __init__(self, download_dir: str = "./downloads"):
        self.download_dir = download_dir
        os.makedirs(download_dir, exist_ok=True)

    def is_social_or_video_host(self, url: str) -> bool:
        domain = urlparse(url).netloc.lower()
        return any(video_domain in domain for video_domain in VIDEO_DOMAINS)

    def extract_with_ytdlp(self, target_url: str) -> List[MediaItem]:
        ydl_opts = {'quiet': True, 'skip_download': True, 'extract_flat': False}
        extracted = []
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(target_url, download=False)
                if not info:
                    return []
                video_url = info.get('url')
                if not video_url and 'formats' in info:
                    formats = [f for f in info['formats'] if f.get('vcodec') != 'none']
                    if formats:
                        video_url = formats[-1].get('url')

                domain = urlparse(target_url).netloc
                if video_url:
                    extracted.append(
                        MediaItem(
                            url=video_url,
                            media_type="video",
                            source_domain=domain,
                            thumbnail=info.get('thumbnail')
                        )
                    )
        except Exception as e:
            logger.warning(f"yt-dlp could not extract stream from {target_url}: {e}")
        return extracted

    def extract_from_webpage(self, target_url: str) -> List[MediaItem]:
        extracted = []
        domain = urlparse(target_url).netloc
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                )
                page.goto(target_url, timeout=20000, wait_until="domcontentloaded")

                # Video source elements
                for el in page.query_selector_all("video source, video"):
                    src = el.get_attribute("src")
                    if src and src.startswith("http") and not src.startswith("blob:"):
                        extracted.append(MediaItem(url=src, media_type="video", source_domain=domain))

                # Image tags
                for el in page.query_selector_all("img"):
                    src = el.get_attribute("src") or el.get_attribute("data-src")
                    if src and src.startswith("http"):
                        if not any(ext in src.lower() for ext in [".svg", "logo", "icon", "avatar", "1x1"]):
                            extracted.append(MediaItem(url=src, media_type="image", source_domain=domain))

                browser.close()
        except Exception as e:
            logger.error(f"Playwright failed for {target_url}: {e}")
        return extracted

    def extract_all(self, target_urls: List[str]) -> List[MediaItem]:
        all_media = []
        for url in target_urls:
            logger.info(f"Extracting assets from: {url}")
            if self.is_social_or_video_host(url):
                all_media.extend(self.extract_with_ytdlp(url))
            else:
                all_media.extend(self.extract_from_webpage(url))
        return all_media