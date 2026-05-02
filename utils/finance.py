"""
utils/finance.py — Fetch financial data via yfinance.

Returns structured dicts used by the Data Agent.
"""

import logging
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


def get_stock_data(ticker: str) -> dict:
    """
    Fetch comprehensive stock data for a given ticker.

    Returns:
        dict with keys: price, history, fundamentals, company_info, derived
    """
    logger.info(f"[Finance] Fetching data for {ticker}")
    t = yf.Ticker(ticker)

    # ── Basic info ──────────────────────────────────────────
    try:
        info = t.info
    except Exception as e:
        logger.error(f"[Finance] Could not fetch info: {e}")
        info = {}

    # ── Price data ──────────────────────────────────────────
    price_data = {
        "current":       _safe(info, "currentPrice") or _safe(info, "regularMarketPrice"),
        "open":          _safe(info, "open") or _safe(info, "regularMarketOpen"),
        "day_high":      _safe(info, "dayHigh") or _safe(info, "regularMarketDayHigh"),
        "day_low":       _safe(info, "dayLow")  or _safe(info, "regularMarketDayLow"),
        "prev_close":    _safe(info, "previousClose"),
        "52w_high":      _safe(info, "fiftyTwoWeekHigh"),
        "52w_low":       _safe(info, "fiftyTwoWeekLow"),
        "currency":      _safe(info, "currency") or "USD",
    }

    # ── Historical price (1Y daily) ─────────────────────────
    try:
        hist = t.history(period="1y")
        history_list = []
        if not hist.empty:
            # Downsample to weekly for API response size
            hist_weekly = hist.resample("W").last()
            for idx, row in hist_weekly.iterrows():
                history_list.append({
                    "date":   idx.strftime("%Y-%m-%d"),
                    "close":  round(float(row["Close"]), 2),
                    "volume": int(row["Volume"]) if not pd.isna(row["Volume"]) else 0,
                })
    except Exception as e:
        logger.warning(f"[Finance] History fetch failed: {e}")
        hist = pd.DataFrame()
        history_list = []

    # ── Fundamentals ────────────────────────────────────────
    fundamentals = {
        "market_cap":         _safe(info, "marketCap"),
        "pe_ratio":           _safe(info, "trailingPE"),
        "forward_pe":         _safe(info, "forwardPE"),
        "ps_ratio":           _safe(info, "priceToSalesTrailing12Months"),
        "pb_ratio":           _safe(info, "priceToBook"),
        "ev_ebitda":          _safe(info, "enterpriseToEbitda"),
        "dividend_yield":     _safe(info, "dividendYield"),
        "beta":               _safe(info, "beta"),
        "eps":                _safe(info, "trailingEps"),
        "revenue":            _safe(info, "totalRevenue"),
        "gross_margins":      _safe(info, "grossMargins"),
        "operating_margins":  _safe(info, "operatingMargins"),
        "profit_margins":     _safe(info, "profitMargins"),
        "debt_to_equity":     _safe(info, "debtToEquity"),
        "return_on_equity":   _safe(info, "returnOnEquity"),
        "free_cashflow":      _safe(info, "freeCashflow"),
        "analyst_target":     _safe(info, "targetMeanPrice"),
        "recommendation":     _safe(info, "recommendationMean"),  # 1=strong buy, 5=sell
    }

    # ── Company info ─────────────────────────────────────────
    company_info = {
        "name":         _safe(info, "longName") or _safe(info, "shortName"),
        "sector":       _safe(info, "sector"),
        "industry":     _safe(info, "industry"),
        "country":      _safe(info, "country"),
        "employees":    _safe(info, "fullTimeEmployees"),
        "description":  (_safe(info, "longBusinessSummary") or "")[:500],
        "website":      _safe(info, "website"),
    }

    # ── Derived metrics ─────────────────────────────────────
    derived = _compute_derived(hist, fundamentals, price_data)

    return {
        "ticker":       ticker,
        "price":        price_data,
        "history":      history_list,
        "fundamentals": fundamentals,
        "company_info": company_info,
        "derived":      derived,
    }


def _compute_derived(hist: pd.DataFrame, fundamentals: dict, price: dict) -> dict:
    """Compute volatility, momentum, liquidity from history."""
    if hist.empty:
        return {
            "volatility":       None,
            "momentum_1m":      None,
            "momentum_3m":      None,
            "avg_volume_10d":   None,
            "price_vs_52w_high":None,
            "price_vs_52w_low": None,
        }

    try:
        returns     = hist["Close"].pct_change().dropna()
        volatility  = round(float(returns.std() * (252 ** 0.5) * 100), 2)  # annualised %

        now        = hist.index[-1]
        m1_ago     = now - timedelta(days=30)
        m3_ago     = now - timedelta(days=90)

        price_now  = float(hist["Close"].iloc[-1])
        price_1m   = float(hist["Close"].asof(m1_ago)) if m1_ago >= hist.index[0] else None
        price_3m   = float(hist["Close"].asof(m3_ago)) if m3_ago >= hist.index[0] else None

        mom_1m = round((price_now / price_1m - 1) * 100, 2) if price_1m else None
        mom_3m = round((price_now / price_3m - 1) * 100, 2) if price_3m else None

        avg_vol    = round(float(hist["Volume"].tail(10).mean())) if "Volume" in hist.columns else None

        h52 = price.get("52w_high")
        l52 = price.get("52w_low")
        vs_high = round((price_now / h52 - 1) * 100, 2) if h52 and h52 > 0 else None
        vs_low  = round((price_now / l52 - 1) * 100, 2) if l52 and l52 > 0 else None

        return {
            "volatility":        volatility,
            "momentum_1m":       mom_1m,
            "momentum_3m":       mom_3m,
            "avg_volume_10d":    avg_vol,
            "price_vs_52w_high": vs_high,
            "price_vs_52w_low":  vs_low,
        }
    except Exception as e:
        logger.warning(f"[Finance] Derived metrics failed: {e}")
        return {}


def _safe(d: dict, key: str):
    """Return d[key] or None, hiding None/nan."""
    val = d.get(key)
    if val is None:
        return None
    try:
        import math
        if isinstance(val, float) and math.isnan(val):
            return None
    except Exception:
        pass
    return val
