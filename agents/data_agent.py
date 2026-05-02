"""
agents/data_agent.py — Data collection agent.

Responsibilities:
  - Fetch all financial data (price, history, fundamentals)
  - Fetch company info (sector, industry, country)
  - Fetch recent news headlines
  - Compute derived metrics (volatility, momentum, liquidity)

LLM: NONE — pure data layer.
"""

import logging
from utils.finance import get_stock_data
from utils.news import get_news

logger = logging.getLogger(__name__)


def run(ticker: str, company_name: str) -> dict:
    """
    Run the data agent.

    Args:
        ticker:       Stock ticker symbol (e.g. "TSLA")
        company_name: Human-readable name (e.g. "Tesla, Inc.")

    Returns:
        dict with all raw + derived data needed by downstream agents.
    """
    logger.info(f"[DataAgent] Starting for {ticker} ({company_name})")

    stock_data = get_stock_data(ticker)
    news       = get_news(ticker)

    result = {
        **stock_data,
        "news": news,
    }

    _log_summary(result)
    return result


def _log_summary(data: dict):
    price = data.get("price", {}).get("current")
    cap   = data.get("fundamentals", {}).get("market_cap")
    pe    = data.get("fundamentals", {}).get("pe_ratio")
    vol   = data.get("derived", {}).get("volatility")
    news_count = len(data.get("news", []))
    logger.info(
        f"[DataAgent] Summary — Price: {price}, MarketCap: {cap}, "
        f"P/E: {pe}, Volatility: {vol}%, News: {news_count} articles"
    )
