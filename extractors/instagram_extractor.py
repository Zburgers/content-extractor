"""
Instagram Reel Extractor

Extracts:
- Title/caption
- Author/creator
- Description
- Transcript (if available via captions)
- Metadata (views, likes, etc.)

Note: Instagram requires browser automation. Uses Playwright.
"""

import re
import time
from typing import Dict, Any
from urllib.parse import urlparse

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
except ImportError:
    sync_playwright = None


class InstagramExtractor:
    """Extract content from Instagram reels."""
    
    def __init__(self, url: str, headless: bool = True):
        self.url = url
        self.headless = headless
        self.data = {}
        
        if sync_playwright is None:
            raise ImportError("playwright not installed. Run: pip install playwright && playwright install")
    
    def extract(self) -> Dict[str, Any]:
        """Extract content from Instagram reel."""
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=self.headless)
                page = browser.new_page(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                
                # Navigate to the reel
                print(f"📱 Loading Instagram reel...")
                page.goto(self.url, timeout=30000)
                
                # Wait for content to load
                time.sleep(3)
                
                # Try to close any cookies/login prompts
                try:
                    page.click('button:has-text("Not Now")', timeout=3000)
                except:
                    pass
                
                try:
                    page.click('button:has-text("Allow")', timeout=3000)
                except:
                    pass
                
                # Extract data
                self.data = self._extract_data(page)
                
                browser.close()
        except PlaywrightTimeout:
            print("⚠️  Timeout loading Instagram page")
            self.data = self._fallback_extract()
        except Exception as e:
            print(f"⚠️  Error: {str(e)}")
            self.data = self._fallback_extract()
        
        return self.data
    
    def _extract_data(self, page) -> Dict[str, Any]:
        """Extract data from loaded page."""
        data = {
            "title": "Instagram Reel",
            "description": "",
            "author": "Unknown",
            "content": "",
            "key_points": [],
            "tags": ["instagram", "reel"],
        }
        
        # Try to get caption/description
        try:
            # Look for caption text
            captions = page.query_selector_all('h1, h2, span')
            for caption in captions:
                text = caption.inner_text()
                if len(text) > 20 and len(text) < 500:
                    if not data["description"]:
                        data["description"] = text
                    break
        except Exception as e:
            print(f"⚠️  Could not extract caption: {e}")
        
        # Try to get author
        try:
            author_elem = page.query_selector('a[href*="/"] h1, a[href*="/"] h2, header span')
            if author_elem:
                data["author"] = author_elem.inner_text().strip()
        except:
            pass
        
        # Try to get engagement metrics
        try:
            likes_elem = page.query_selector('span:has-text("likes"), span:has-text("views")')
            if likes_elem:
                data["views"] = likes_elem.inner_text().strip()
        except:
            pass
        
        # Extract any visible text as content
        try:
            # Get all text content
            body_text = page.inner_text('body')
            
            # Filter for meaningful content
            lines = body_text.split('\n')
            meaningful_lines = [
                line.strip() for line in lines 
                if len(line.strip()) > 30 and len(line.strip()) < 300
            ]
            
            data["content"] = "\n\n".join(meaningful_lines[:10])[:5000]
        except Exception as e:
            print(f"⚠️  Could not extract page text: {e}")
        
        # Generate key points from description
        if data["description"]:
            sentences = data["description"].split('.')[:3]
            data["key_points"] = [s.strip() + '.' for s in sentences if len(s.strip()) > 20]
        
        # Add URL-based tags
        parsed = urlparse(self.url)
        if '/reel/' in parsed.path:
            data["tags"].append("reel")
        if '/video/' in parsed.path:
            data["tags"].append("video")
        
        return data
    
    def _fallback_extract(self) -> Dict[str, Any]:
        """Fallback extraction when browser automation fails."""
        print("⚠️  Using fallback extraction method...")
        
        # Try to extract what we can from the URL itself
        data = {
            "title": "Instagram Content",
            "description": "[Could not extract - Instagram requires login]",
            "author": "Unknown",
            "content": "",
            "key_points": [
                "Instagram content extraction requires browser automation",
                "Consider using Instagram's official API or downloading the video manually",
            ],
            "tags": ["instagram", "fallback"],
        }
        
        # Extract reel ID from URL
        try:
            parsed = urlparse(self.url)
            path_parts = parsed.path.split('/')
            for i, part in enumerate(path_parts):
                if part in ['reel', 'p', 'tv'] and i + 1 < len(path_parts):
                    reel_id = path_parts[i + 1]
                    data["key_points"].append(f"Reel ID: {reel_id}")
                    break
        except:
            pass
        
        return data
