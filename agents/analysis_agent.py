"""
agents/analysis_agent.py — Quantitative analysis agent.

Responsibilities:
  - Trend detection (uptrend / downtrend / sideways)
  - Valuation classification (overvalued / fair / undervalued)
  - Risk scoring (0–10)
  - Pattern detection (breakout, oversold, overbought, etc.)

LLM: Gemini 1.5 Flash (free tier, good at structured analysis)
     → Get key: https://aistudio.google.com/app/apikey
     → Set: GEMINI_API_KEY=AIza...

Falls back to rule-based analysis if API key missing.
"""

import logging
import json
from config import AGENT_LLM_MAP, DEBUG
from utils.llm import call_llm, parse_llm_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a senior quantitative analyst at a top hedge fund.
Your role: analyze stock data and return a clean JSON assessment.

CRITICAL: Respond ONLY with valid JSON. No markdown, no explanation outside JSON.

JSON format:
{
  "trend":              "Uptrend" | "Downtrend" | "Sideways",
  "trend_strength":     "Strong" | "Moderate" | "Weak",
  "valuation":          "Overvalued" | "Fairly Valued" | "Undervalued",
  "risk_score":         <number 0–10>,
  "risk_label":         "Low" | "Medium" | "High" | "Very High",
  "patterns":           [<string>, ...],
  "key_metrics_summary": <2-sentence plain-English summary>,
  "analyst_signals":    [<string>, ...]
}
""".strip()


def run(data: dict) -> dict:
    """
    Run the analysis agent.

    Args:
        data: Output from data_agent.run()

    Returns:
        dict with trend, valuation, risk, patterns
    """
    logger.info("[AnalysisAgent] Running quantitative analysis")

    user_prompt = _build_prompt(data)
    provider    = AGENT_LLM_MAP["analysis"]

    try:
        raw      = call_llm(provider, SYSTEM_PROMPT, user_prompt)
        analysis = parse_llm_json(raw)

        if "raw" in analysis or "error" in analysis:
            logger.warning("[AnalysisAgent] LLM JSON parse failed, using rule-based fallback")
            analysis = _rule_based_analysis(data)
    except Exception as e:
        logger.warning(f"[AnalysisAgent] LLM call failed ({e}), using rule-based fallback")
        analysis = _rule_based_analysis(data)

    logger.info(f"[AnalysisAgent] Trend={analysis.get('trend')}, Risk={analysis.get('risk_score')}")
    return analysis


# ─────────────────────────────────────────────
# PROMPT BUILDER
# ─────────────────────────────────────────────

def _build_prompt(data: dict) -> str:
    p  = data.get("price", {})
    f  = data.get("fundamentals", {})
    d  = data.get("derived", {})
    ci = data.get("company_info", {})

    return f"""
Analyze this stock data and return JSON:

Ticker: {data.get('ticker')}
Company: {ci.get('name')} | Sector: {ci.get('sector')} | Industry: {ci.get('industry')}

PRICE DATA:
  Current Price:  {p.get('current')}
  52W High:       {p.get('52w_high')}
  52W Low:        {p.get('52w_low')}
  vs 52W High:    {d.get('price_vs_52w_high')}%
  vs 52W Low:     {d.get('price_vs_52w_low')}%

MOMENTUM:
  1-Month:        {d.get('momentum_1m')}%
  3-Month:        {d.get('momentum_3m')}%
  Volatility:     {d.get('volatility')}% (annualized)

VALUATION:
  P/E Ratio:      {f.get('pe_ratio')}
  Forward P/E:    {f.get('forward_pe')}
  P/S Ratio:      {f.get('ps_ratio')}
  P/B Ratio:      {f.get('pb_ratio')}
  EV/EBITDA:      {f.get('ev_ebitda')}
  Beta:           {f.get('beta')}

FINANCIALS:
  Market Cap:     {f.get('market_cap')}
  Revenue:        {f.get('revenue')}
  Gross Margin:   {f.get('gross_margins')}
  Profit Margin:  {f.get('profit_margins')}
  ROE:            {f.get('return_on_equity')}
  Free Cashflow:  {f.get('free_cashflow')}
  Debt/Equity:    {f.get('debt_to_equity')}
  Analyst Target: {f.get('analyst_target')}
  Recommendation: {f.get('recommendation')} (1=strong buy, 5=strong sell)
""".strip()


# ─────────────────────────────────────────────
# RULE-BASED FALLBACK
# ─────────────────────────────────────────────

def _rule_based_analysis(data: dict) -> dict:
    """Pure Python fallback — no LLM needed."""
    d = data.get("derived", {})
    f = data.get("fundamentals", {})
    p = data.get("price", {})

    # ── Trend ───────────────────────────────
    m1 = d.get("momentum_1m") or 0
    m3 = d.get("momentum_3m") or 0
    combined = (m1 + m3) / 2

    if combined > 5:
        trend, strength = "Uptrend", "Strong" if combined > 15 else "Moderate"
    elif combined < -5:
        trend, strength = "Downtrend", "Strong" if combined < -15 else "Moderate"
    else:
        trend, strength = "Sideways", "Weak"

    # ── Valuation ───────────────────────────
    pe = f.get("pe_ratio")
    if pe is None:
        valuation = "Unclear"
    elif pe < 15:
        valuation = "Undervalued"
    elif pe < 30:
        valuation = "Fairly Valued"
    else:
        valuation = "Overvalued"

    # ── Risk ────────────────────────────────
    vol = d.get("volatility") or 20
    beta = f.get("beta") or 1.0
    de = f.get("debt_to_equity") or 0

    risk_score = 0
    risk_score += min(4, vol / 10)      # volatility contribution
    risk_score += min(3, abs(beta - 1))  # beta deviation
    risk_score += min(3, de / 100)       # leverage
    risk_score = round(min(10, risk_score), 1)

    if risk_score < 3:
        risk_label = "Low"
    elif risk_score < 6:
        risk_label = "Medium"
    elif risk_score < 8:
        risk_label = "High"
    else:
        risk_label = "Very High"

    # ── Patterns ────────────────────────────
    patterns = []
    vs_high = d.get("price_vs_52w_high")
    vs_low  = d.get("price_vs_52w_low")
    if vs_high and vs_high > -5:
        patterns.append("Near 52-week high — potential resistance")
    if vs_low and vs_low < 10:
        patterns.append("Near 52-week low — potential support")
    if vol > 40:
        patterns.append("High volatility — wide price swings expected")
    if beta and beta > 1.5:
        patterns.append("High beta — amplified market moves")

    return {
        "trend":               trend,
        "trend_strength":      strength,
        "valuation":           valuation,
        "risk_score":          risk_score,
        "risk_label":          risk_label,
        "patterns":            patterns,
        "key_metrics_summary": f"1M momentum: {m1:.1f}%, 3M: {m3:.1f}%. P/E: {pe}.",
        "analyst_signals":     [],
    }
