"""
utils/resolver.py — Convert a user query (company name) to a stock ticker.

Strategy (in order of preference):
  1. Predefined mapping for top 100 companies (instant, no API needed)
  2. yfinance search fallback
  3. Raise CompanyNotFoundError with suggestions

Returns a ResolvedCompany dataclass with:
  - ticker:   str  (e.g. "TSLA")
  - name:     str  (e.g. "Tesla, Inc.")
  - exchange: str  (e.g. "NASDAQ")
"""

from __future__ import annotations
import logging
from dataclasses import dataclass
from typing import Optional
import yfinance as yf

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# RESULT TYPE
# ─────────────────────────────────────────────

@dataclass
class ResolvedCompany:
    ticker:   str
    name:     str
    exchange: str


class CompanyNotFoundError(Exception):
    def __init__(self, query: str, suggestions: list[dict]):
        self.query       = query
        self.suggestions = suggestions
        super().__init__(f"Company not found: '{query}'")


# ─────────────────────────────────────────────
# PREDEFINED MAP  (canonical → ticker)
# ─────────────────────────────────────────────
# Keys are LOWERCASE for case-insensitive matching.

COMPANY_MAP: dict[str, dict] = {
    # Tech — US
    "apple":        {"ticker": "AAPL",  "name": "Apple Inc.",             "exchange": "NASDAQ"},
    "microsoft":    {"ticker": "MSFT",  "name": "Microsoft Corp.",        "exchange": "NASDAQ"},
    "google":       {"ticker": "GOOGL", "name": "Alphabet Inc.",          "exchange": "NASDAQ"},
    "alphabet":     {"ticker": "GOOGL", "name": "Alphabet Inc.",          "exchange": "NASDAQ"},
    "amazon":       {"ticker": "AMZN",  "name": "Amazon.com Inc.",        "exchange": "NASDAQ"},
    "meta":         {"ticker": "META",  "name": "Meta Platforms Inc.",    "exchange": "NASDAQ"},
    "facebook":     {"ticker": "META",  "name": "Meta Platforms Inc.",    "exchange": "NASDAQ"},
    "tesla":        {"ticker": "TSLA",  "name": "Tesla, Inc.",            "exchange": "NASDAQ"},
    "nvidia":       {"ticker": "NVDA",  "name": "NVIDIA Corp.",           "exchange": "NASDAQ"},
    "netflix":      {"ticker": "NFLX",  "name": "Netflix Inc.",           "exchange": "NASDAQ"},
    "intel":        {"ticker": "INTC",  "name": "Intel Corp.",            "exchange": "NASDAQ"},
    "amd":          {"ticker": "AMD",   "name": "Advanced Micro Devices", "exchange": "NASDAQ"},
    "qualcomm":     {"ticker": "QCOM",  "name": "Qualcomm Inc.",          "exchange": "NASDAQ"},
    "salesforce":   {"ticker": "CRM",   "name": "Salesforce Inc.",        "exchange": "NYSE"},
    "adobe":        {"ticker": "ADBE",  "name": "Adobe Inc.",             "exchange": "NASDAQ"},
    "oracle":       {"ticker": "ORCL",  "name": "Oracle Corp.",           "exchange": "NYSE"},
    "ibm":          {"ticker": "IBM",   "name": "IBM Corp.",              "exchange": "NYSE"},
    "shopify":      {"ticker": "SHOP",  "name": "Shopify Inc.",           "exchange": "NYSE"},
    "paypal":       {"ticker": "PYPL",  "name": "PayPal Holdings",        "exchange": "NASDAQ"},
    "uber":         {"ticker": "UBER",  "name": "Uber Technologies",      "exchange": "NYSE"},
    "airbnb":       {"ticker": "ABNB",  "name": "Airbnb Inc.",            "exchange": "NASDAQ"},
    "spotify":      {"ticker": "SPOT",  "name": "Spotify Technology",     "exchange": "NYSE"},
    "twitter":      {"ticker": "X",     "name": "X Corp (Twitter)",       "exchange": "NYSE"},
    "snapchat":     {"ticker": "SNAP",  "name": "Snap Inc.",              "exchange": "NYSE"},
    "snap":         {"ticker": "SNAP",  "name": "Snap Inc.",              "exchange": "NYSE"},
    "zoom":         {"ticker": "ZM",    "name": "Zoom Video Communications","exchange": "NASDAQ"},
    "palantir":     {"ticker": "PLTR",  "name": "Palantir Technologies",  "exchange": "NYSE"},
    "crowdstrike":  {"ticker": "CRWD",  "name": "CrowdStrike Holdings",   "exchange": "NASDAQ"},
    "datadog":      {"ticker": "DDOG",  "name": "Datadog Inc.",           "exchange": "NASDAQ"},
    "snowflake":    {"ticker": "SNOW",  "name": "Snowflake Inc.",         "exchange": "NYSE"},
    "coinbase":     {"ticker": "COIN",  "name": "Coinbase Global",        "exchange": "NASDAQ"},
    "robinhood":    {"ticker": "HOOD",  "name": "Robinhood Markets",      "exchange": "NASDAQ"},
    "arm":          {"ticker": "ARM",   "name": "Arm Holdings",           "exchange": "NASDAQ"},
    "openai":       {"ticker": "N/A",   "name": "OpenAI (private)",       "exchange": "Private"},
    "anthropic":    {"ticker": "N/A",   "name": "Anthropic (private)",    "exchange": "Private"},

    # Finance — US
    "jpmorgan":     {"ticker": "JPM",   "name": "JPMorgan Chase & Co.",   "exchange": "NYSE"},
    "jp morgan":    {"ticker": "JPM",   "name": "JPMorgan Chase & Co.",   "exchange": "NYSE"},
    "goldman sachs":{"ticker": "GS",    "name": "Goldman Sachs Group",    "exchange": "NYSE"},
    "goldman":      {"ticker": "GS",    "name": "Goldman Sachs Group",    "exchange": "NYSE"},
    "morgan stanley":{"ticker": "MS",   "name": "Morgan Stanley",         "exchange": "NYSE"},
    "bank of america":{"ticker": "BAC", "name": "Bank of America Corp.",  "exchange": "NYSE"},
    "visa":         {"ticker": "V",     "name": "Visa Inc.",              "exchange": "NYSE"},
    "mastercard":   {"ticker": "MA",    "name": "Mastercard Inc.",        "exchange": "NYSE"},
    "blackrock":    {"ticker": "BLK",   "name": "BlackRock Inc.",         "exchange": "NYSE"},
    "berkshire":    {"ticker": "BRK-B", "name": "Berkshire Hathaway",     "exchange": "NYSE"},

    # European / Global
    "sap":          {"ticker": "SAP",   "name": "SAP SE",                 "exchange": "NYSE"},
    "siemens":      {"ticker": "SIEGY", "name": "Siemens AG",             "exchange": "OTC"},
    "volkswagen":   {"ticker": "VWAGY", "name": "Volkswagen AG",          "exchange": "OTC"},
    "bmw":          {"ticker": "BMWYY", "name": "BMW AG",                 "exchange": "OTC"},
    "mercedes":     {"ticker": "MBGYY", "name": "Mercedes-Benz Group",    "exchange": "OTC"},
    "shell":        {"ticker": "SHEL",  "name": "Shell PLC",              "exchange": "NYSE"},
    "bp":           {"ticker": "BP",    "name": "BP PLC",                 "exchange": "NYSE"},
    "asml":         {"ticker": "ASML",  "name": "ASML Holding",           "exchange": "NASDAQ"},
    "lvmh":         {"ticker": "LVMHF", "name": "LVMH Moët Hennessy",     "exchange": "OTC"},
    "nestle":       {"ticker": "NSRGY", "name": "Nestlé S.A.",            "exchange": "OTC"},
    "novartis":     {"ticker": "NVS",   "name": "Novartis AG",            "exchange": "NYSE"},
    "roche":        {"ticker": "RHHBY", "name": "Roche Holding AG",       "exchange": "OTC"},
    "samsung":      {"ticker": "SSNLF", "name": "Samsung Electronics",    "exchange": "OTC"},
    "toyota":       {"ticker": "TM",    "name": "Toyota Motor Corp.",     "exchange": "NYSE"},
    "sony":         {"ticker": "SONY",  "name": "Sony Group Corp.",       "exchange": "NYSE"},
    "alibaba":      {"ticker": "BABA",  "name": "Alibaba Group",          "exchange": "NYSE"},
    "tencent":      {"ticker": "TCEHY", "name": "Tencent Holdings",       "exchange": "OTC"},
    "baidu":        {"ticker": "BIDU",  "name": "Baidu Inc.",             "exchange": "NASDAQ"},

    # Energy / Industry
    "exxon":        {"ticker": "XOM",   "name": "Exxon Mobil Corp.",      "exchange": "NYSE"},
    "chevron":      {"ticker": "CVX",   "name": "Chevron Corp.",          "exchange": "NYSE"},
    "johnson":      {"ticker": "JNJ",   "name": "Johnson & Johnson",      "exchange": "NYSE"},
    "pfizer":       {"ticker": "PFE",   "name": "Pfizer Inc.",            "exchange": "NYSE"},
    "moderna":      {"ticker": "MRNA",  "name": "Moderna Inc.",           "exchange": "NASDAQ"},
    "walmart":      {"ticker": "WMT",   "name": "Walmart Inc.",           "exchange": "NYSE"},
    "costco":       {"ticker": "COST",  "name": "Costco Wholesale",       "exchange": "NASDAQ"},
    "mcdonald":     {"ticker": "MCD",   "name": "McDonald's Corp.",       "exchange": "NYSE"},
    "mcdonalds":    {"ticker": "MCD",   "name": "McDonald's Corp.",       "exchange": "NYSE"},
    "coca cola":    {"ticker": "KO",    "name": "Coca-Cola Company",      "exchange": "NYSE"},
    "coca-cola":    {"ticker": "KO",    "name": "Coca-Cola Company",      "exchange": "NYSE"},
    "pepsi":        {"ticker": "PEP",   "name": "PepsiCo Inc.",           "exchange": "NASDAQ"},
    "disney":       {"ticker": "DIS",   "name": "Walt Disney Company",    "exchange": "NYSE"},
    "boeing":       {"ticker": "BA",    "name": "Boeing Company",         "exchange": "NYSE"},
    "spacex":       {"ticker": "N/A",   "name": "SpaceX (private)",       "exchange": "Private"},
}


# ─────────────────────────────────────────────
# MAIN RESOLVER
# ─────────────────────────────────────────────

def resolve_company_to_ticker(query: str) -> ResolvedCompany:
    """
    Convert user query to a ResolvedCompany.
    Raises CompanyNotFoundError if nothing found.
    """
    q = query.strip().lower()
    logger.info(f"[Resolver] Resolving: '{query}'")

    # 1. Direct map lookup
    if q in COMPANY_MAP:
        entry = COMPANY_MAP[q]
        logger.info(f"[Resolver] Found in map: {entry['ticker']}")
        return ResolvedCompany(**entry)

    # 2. Partial match in map
    for key, entry in COMPANY_MAP.items():
        if q in key or key in q:
            logger.info(f"[Resolver] Partial match '{key}' → {entry['ticker']}")
            return ResolvedCompany(**entry)

    # 3. Treat query as a raw ticker (e.g. user typed "TSLA")
    ticker_upper = query.strip().upper()
    try:
        info = yf.Ticker(ticker_upper).info
        if info and info.get("regularMarketPrice") or info.get("currentPrice") or info.get("marketCap"):
            name = info.get("longName") or info.get("shortName") or ticker_upper
            exchange = info.get("exchange") or "Unknown"
            logger.info(f"[Resolver] Resolved via yfinance ticker: {ticker_upper}")
            return ResolvedCompany(ticker=ticker_upper, name=name, exchange=exchange)
    except Exception:
        pass

    # 4. yfinance search
    try:
        results = yf.Search(query, max_results=5).quotes
        if results:
            best = results[0]
            ticker   = best.get("symbol", "")
            name     = best.get("longname") or best.get("shortname") or ticker
            exchange = best.get("exchange") or "Unknown"
            if ticker:
                logger.info(f"[Resolver] yfinance search → {ticker}")
                return ResolvedCompany(ticker=ticker, name=name, exchange=exchange)
    except Exception as e:
        logger.warning(f"[Resolver] yfinance search failed: {e}")

    # 5. Nothing found — raise with suggestions
    suggestions = get_suggestions(query)
    raise CompanyNotFoundError(query=query, suggestions=suggestions)


# ─────────────────────────────────────────────
# SUGGESTIONS
# ─────────────────────────────────────────────

def get_suggestions(query: str) -> list[dict]:
    """
    Return top matching companies for autocomplete UI.

    Example:
        get_suggestions("tes")
        → [{"name": "Tesla, Inc.", "ticker": "TSLA", "exchange": "NASDAQ"}, ...]
    """
    q = query.strip().lower()
    if len(q) < 1:
        return []

    results = []
    for key, entry in COMPANY_MAP.items():
        if q in key or q in entry["name"].lower() or q in entry["ticker"].lower():
            results.append({
                "name":     entry["name"],
                "ticker":   entry["ticker"],
                "exchange": entry["exchange"],
            })
        if len(results) >= 6:
            break

    # Also try yfinance for unknown partial queries
    if len(results) < 3:
        try:
            yf_results = yf.Search(query, max_results=5).quotes
            for r in yf_results:
                ticker = r.get("symbol", "")
                name   = r.get("longname") or r.get("shortname") or ticker
                exch   = r.get("exchange") or ""
                if ticker and not any(x["ticker"] == ticker for x in results):
                    results.append({"name": name, "ticker": ticker, "exchange": exch})
        except Exception:
            pass

    return results[:6]
