"""
api.py — FastAPI backend for the Autonomous Portfolio Intelligence Agent.

Endpoints:
  POST /analyze          → full analysis pipeline
  GET  /suggest          → autocomplete company suggestions
  GET  /health           → health check

Run with:
  uvicorn api:app --reload --port 8000
"""

import logging
import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import DEBUG
from utils.resolver import resolve_company_to_ticker, get_suggestions, CompanyNotFoundError
import agents.data_agent      as data_agent
import agents.analysis_agent  as analysis_agent
import agents.sentiment_agent as sentiment_agent
import agents.decision_agent  as decision_agent

# ─────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────

logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# APP
# ─────────────────────────────────────────────

app = FastAPI(
    title="Autonomous Portfolio Intelligence Agent",
    description=(
        "AI-powered investment analysis. "
        "Type a company name — get a full BUY/HOLD/SELL decision with reasoning."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten for production
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────
# REQUEST / RESPONSE MODELS
# ─────────────────────────────────────────────

class AnalyzeRequest(BaseModel):
    query: str = Field(..., example="Tesla", description="Company name or ticker")

class SuggestRequest(BaseModel):
    query: str = Field(..., example="App")


# ─────────────────────────────────────────────
# HEALTH
# ─────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "service": "portfolio-intelligence-agent"}


# ─────────────────────────────────────────────
# SUGGESTIONS  (autocomplete)
# ─────────────────────────────────────────────

@app.get("/suggest")
def suggest(q: str = ""):
    """
    Return company suggestions for autocomplete.

    GET /suggest?q=tes
    → [{"name": "Tesla, Inc.", "ticker": "TSLA", "exchange": "NASDAQ"}, ...]
    """
    if not q or len(q.strip()) < 1:
        return {"suggestions": []}
    results = get_suggestions(q.strip())
    return {"suggestions": results}


# ─────────────────────────────────────────────
# MAIN ANALYSIS PIPELINE
# ─────────────────────────────────────────────

@app.post("/analyze")
def analyze(request: AnalyzeRequest):
    """
    Full analysis pipeline.

    Input:  { "query": "Tesla" }
    Output: structured investment report with BUY/HOLD/SELL decision.
    """
    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="query must not be empty")

    start = time.time()
    logger.info(f"[API] /analyze → query='{query}'")

    # ── Step 1: Resolve company → ticker ─────────────────────
    logger.info("[API] Step 1: Resolving company name")
    try:
        resolved = resolve_company_to_ticker(query)
    except CompanyNotFoundError as e:
        logger.warning(f"[API] Company not found: '{query}'")
        return {
            "status":      "not_found",
            "query":       query,
            "message":     f"Could not find a company matching '{query}'.",
            "suggestions": e.suggestions,
        }
    except Exception as e:
        logger.error(f"[API] Resolver error: {e}")
        raise HTTPException(status_code=500, detail=f"Resolver error: {str(e)}")

    logger.info(f"[API] Resolved: {resolved.name} ({resolved.ticker}) on {resolved.exchange}")

    # Guard: private companies have no ticker data
    if resolved.ticker == "N/A":
        return {
            "status":  "private_company",
            "query":   query,
            "company": resolved.name,
            "message": f"{resolved.name} is a private company and is not publicly traded.",
        }

    # ── Step 2: Fetch data ───────────────────────────────────
    logger.info(f"[API] Step 2: Fetching market data for {resolved.ticker}")
    try:
        data = data_agent.run(resolved.ticker, resolved.name)
    except Exception as e:
        logger.error(f"[API] Data agent error: {e}")
        raise HTTPException(status_code=502, detail=f"Data fetch error: {str(e)}")

    # ── Step 3: Quantitative analysis ───────────────────────
    logger.info("[API] Step 3: Running quantitative analysis")
    try:
        analysis = analysis_agent.run(data)
    except Exception as e:
        logger.error(f"[API] Analysis agent error: {e}")
        analysis = {}

    # ── Step 4: Sentiment + debate ──────────────────────────
    logger.info("[API] Step 4: Sentiment analysis + bull/bear debate")
    try:
        sentiment = sentiment_agent.run(data, analysis)
    except Exception as e:
        logger.error(f"[API] Sentiment agent error: {e}")
        sentiment = {}

    # ── Step 5: Final decision ──────────────────────────────
    logger.info("[API] Step 5: Generating final investment decision")
    try:
        decision = decision_agent.run(data, analysis, sentiment)
    except Exception as e:
        logger.error(f"[API] Decision agent error: {e}")
        decision = {}

    # ── Step 6: Build response ──────────────────────────────
    elapsed = round(time.time() - start, 2)
    logger.info(f"[API] Pipeline complete in {elapsed}s — {decision.get('decision', '?')}")

    return _build_response(query, resolved, data, analysis, sentiment, decision, elapsed)


# ─────────────────────────────────────────────
# RESPONSE BUILDER
# ─────────────────────────────────────────────

def _build_response(query, resolved, data, analysis, sentiment, decision, elapsed):
    p  = data.get("price", {})
    f  = data.get("fundamentals", {})
    d  = data.get("derived", {})
    ci = data.get("company_info", {})

    def _fmt(val, suffix="", prefix=""):
        if val is None:
            return "N/A"
        if isinstance(val, float):
            return f"{prefix}{val:,.2f}{suffix}"
        if isinstance(val, int):
            return f"{prefix}{val:,}{suffix}"
        return str(val)

    def _fmt_large(val):
        if val is None:
            return "N/A"
        if val >= 1e12:
            return f"${val/1e12:.2f}T"
        if val >= 1e9:
            return f"${val/1e9:.2f}B"
        if val >= 1e6:
            return f"${val/1e6:.2f}M"
        return f"${val:,.0f}"

    return {
        "status":   "success",
        "query":    query,
        "metadata": {
            "ticker":        resolved.ticker,
            "company_name":  resolved.name,
            "exchange":      resolved.exchange,
            "sector":        ci.get("sector"),
            "industry":      ci.get("industry"),
            "country":       ci.get("country"),
            "analysis_time_seconds": elapsed,
        },
        "snapshot": {
            "current_price":    _fmt(p.get("current"), prefix=p.get("currency", "$") + " "),
            "day_high":         _fmt(p.get("day_high"), prefix="$"),
            "day_low":          _fmt(p.get("day_low"), prefix="$"),
            "52w_high":         _fmt(p.get("52w_high"), prefix="$"),
            "52w_low":          _fmt(p.get("52w_low"), prefix="$"),
            "market_cap":       _fmt_large(f.get("market_cap")),
            "pe_ratio":         _fmt(f.get("pe_ratio")),
            "forward_pe":       _fmt(f.get("forward_pe")),
            "beta":             _fmt(f.get("beta")),
            "dividend_yield":   _fmt(f.get("dividend_yield"), suffix="%") if f.get("dividend_yield") else "None",
            "momentum_1m":      _fmt(d.get("momentum_1m"), suffix="%"),
            "momentum_3m":      _fmt(d.get("momentum_3m"), suffix="%"),
            "volatility":       _fmt(d.get("volatility"), suffix="%"),
        },
        "analysis": {
            "trend":                 analysis.get("trend"),
            "trend_strength":        analysis.get("trend_strength"),
            "valuation":             analysis.get("valuation"),
            "risk_score":            analysis.get("risk_score"),
            "risk_label":            analysis.get("risk_label"),
            "patterns":              analysis.get("patterns", []),
            "key_metrics_summary":   analysis.get("key_metrics_summary"),
            "analyst_signals":       analysis.get("analyst_signals", []),
        },
        "sentiment": {
            "label":             sentiment.get("sentiment_label"),
            "score":             sentiment.get("sentiment_score"),
            "market_psychology": sentiment.get("market_psychology"),
            "key_drivers":       sentiment.get("key_drivers", []),
            "overall_narrative": sentiment.get("overall_narrative"),
            "bull_case":         sentiment.get("bull_case", {}),
            "bear_case":         sentiment.get("bear_case", {}),
        },
        "decision": {
            "verdict":              decision.get("decision"),
            "confidence":           decision.get("confidence"),
            "time_horizon":         decision.get("time_horizon"),
            "primary_reason":       decision.get("primary_reason"),
            "supporting_reasons":   decision.get("supporting_reasons", []),
            "biggest_risk":         decision.get("biggest_risk"),
            "price_target_note":    decision.get("price_target_note"),
            "summary_for_layperson":decision.get("summary_for_layperson"),
        },
        "news_headlines": [
            {"title": a.get("title"), "publisher": a.get("publisher"), "published": a.get("published")}
            for a in data.get("news", [])[:5]
        ],
        "price_history": data.get("history", []),
    }
