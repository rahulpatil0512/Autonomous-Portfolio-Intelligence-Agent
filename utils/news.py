"""
utils/news.py — Fetch recent news for a stock ticker.

Uses yfinance built-in news (no API key needed).
Falls back to empty list on failure.
"""

import logging
import yfinance as yf
from config import NEWS_ARTICLE_COUNT

logger = logging.getLogger(__name__)


def get_news(ticker: str) -> list[dict]:
    """
    Return recent news articles for a ticker.

    Each article:
        {
            "title":     str,
            "publisher": str,
            "link":      str,
            "published": str,  # ISO timestamp or human readable
            "summary":   str,
        }
    """
    logger.info(f"[News] Fetching news for {ticker}")
    try:
        t       = yf.Ticker(ticker)
        raw     = t.news or []
        articles = []
        for item in raw[:NEWS_ARTICLE_COUNT]:
            content = item.get("content", {})
            title   = content.get("title") or item.get("title", "")
            summary = content.get("summary") or ""
            pub_obj = content.get("provider", {})
            publisher = pub_obj.get("displayName") if isinstance(pub_obj, dict) else str(pub_obj)
            pub_date = content.get("pubDate") or ""
            link = ""
            canonical = content.get("canonicalUrl", {})
            if isinstance(canonical, dict):
                link = canonical.get("url", "")

            articles.append({
                "title":     title,
                "publisher": publisher or "Unknown",
                "link":      link,
                "published": pub_date,
                "summary":   summary[:300],
            })
        logger.info(f"[News] Found {len(articles)} articles")
        return articles
    except Exception as e:
        logger.warning(f"[News] Failed to fetch news for {ticker}: {e}")
        return []
