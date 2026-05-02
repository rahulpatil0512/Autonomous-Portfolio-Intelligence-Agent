"""
agents/sentiment_agent.py — Sentiment + Debate Agent.

Responsibilities:
  - Analyze news sentiment (positive / neutral / negative)
  - Identify key drivers from headlines
  - Assess market psychology (fear / optimism / hype / FUD)
  - Generate structured BULL vs BEAR debate

LLM: Claude (claude-sonnet-4) — best at nuanced reasoning, tone analysis,
     and generating compelling opposing arguments.
     → Get key: https://console.anthropic.com/
     → Set: ANTHROPIC_API_KEY=sk-ant-...

Falls back to keyword-based analysis if API key missing.
"""

import logging
import json
from config import AGENT_LLM_MAP
from utils.llm import call_llm, parse_llm_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a senior market analyst and expert at reading market narratives.
Your role: analyze news sentiment and generate bull/bear debate.

CRITICAL: Respond ONLY with valid JSON. No markdown, no explanation outside JSON.

JSON format:
{
  "sentiment_score":   <number -1.0 to 1.0>,
  "sentiment_label":   "Very Bearish" | "Bearish" | "Neutral" | "Bullish" | "Very Bullish",
  "market_psychology": "Fear" | "Uncertainty" | "Neutral" | "Optimism" | "Hype/FOMO",
  "key_drivers":       [<string>, ...],
  "bull_case": {
    "headline":   <one strong sentence>,
    "arguments":  [<string>, <string>, <string>]
  },
  "bear_case": {
    "headline":   <one strong sentence>,
    "arguments":  [<string>, <string>, <string>]
  },
  "overall_narrative": <2–3 sentence synthesis of the market story>
}
""".strip()


def run(data: dict, analysis: dict) -> dict:
    """
    Run the sentiment and debate agent.

    Args:
        data:     Output from data_agent.run()
        analysis: Output from analysis_agent.run()

    Returns:
        dict with sentiment, bull case, bear case, narrative
    """
    logger.info("[SentimentAgent] Analyzing sentiment and generating debate")

    user_prompt = _build_prompt(data, analysis)
    provider    = AGENT_LLM_MAP["sentiment"]

    try:
        raw    = call_llm(provider, SYSTEM_PROMPT, user_prompt)
        result = parse_llm_json(raw)
        if "raw" in result or "error" in result:
            logger.warning("[SentimentAgent] LLM JSON parse failed, using rule-based fallback")
            result = _rule_based_sentiment(data, analysis)
    except Exception as e:
        logger.warning(f"[SentimentAgent] LLM call failed ({e}), using rule-based fallback")
        result = _rule_based_sentiment(data, analysis)

    logger.info(f"[SentimentAgent] Sentiment={result.get('sentiment_label')}, Psychology={result.get('market_psychology')}")
    return result


# ─────────────────────────────────────────────
# PROMPT BUILDER
# ─────────────────────────────────────────────

def _build_prompt(data: dict, analysis: dict) -> str:
    ci   = data.get("company_info", {})
    news = data.get("news", [])
    p    = data.get("price", {})
    d    = data.get("derived", {})

    headlines = "\n".join(
        f"- [{a.get('publisher','?')}] {a.get('title', '')} | {a.get('summary','')[:120]}"
        for a in news[:8]
    ) or "No recent news available."

    return f"""
Company: {ci.get('name')} ({data.get('ticker')})
Sector:  {ci.get('sector')} | {ci.get('industry')}

PRICE CONTEXT:
  1M Momentum: {d.get('momentum_1m')}%
  3M Momentum: {d.get('momentum_3m')}%
  Trend:       {analysis.get('trend')} ({analysis.get('trend_strength')})
  Valuation:   {analysis.get('valuation')}
  Risk Score:  {analysis.get('risk_score')}/10

RECENT NEWS HEADLINES:
{headlines}

Generate a sentiment analysis and bull/bear debate based on the above.
Be specific, data-driven, and avoid generic statements.
""".strip()


# ─────────────────────────────────────────────
# RULE-BASED FALLBACK
# ─────────────────────────────────────────────

BULLISH_WORDS = {"surge", "beat", "growth", "record", "rally", "strong", "profit", "gain", "upgrade", "buy", "bullish", "launch", "partnership", "wins"}
BEARISH_WORDS = {"miss", "decline", "loss", "cut", "downgrade", "sell", "bearish", "debt", "layoff", "lawsuit", "recall", "warning", "risk", "plunge", "crash"}

def _rule_based_sentiment(data: dict, analysis: dict) -> dict:
    news = data.get("news", [])
    ci   = data.get("company_info", {})
    d    = data.get("derived", {})

    bull_count = 0
    bear_count = 0
    drivers    = []

    for article in news:
        text = (article.get("title", "") + " " + article.get("summary", "")).lower()
        b = sum(1 for w in BULLISH_WORDS if w in text)
        e = sum(1 for w in BEARISH_WORDS if w in text)
        bull_count += b
        bear_count += e
        if b > e and article.get("title"):
            drivers.append(f"Positive: {article['title'][:80]}")
        elif e > b and article.get("title"):
            drivers.append(f"Concern: {article['title'][:80]}")

    total = bull_count + bear_count or 1
    score = round((bull_count - bear_count) / total, 2)

    if score > 0.4:
        label, psych = "Bullish", "Optimism"
    elif score > 0.1:
        label, psych = "Bullish", "Neutral"
    elif score < -0.4:
        label, psych = "Bearish", "Fear"
    elif score < -0.1:
        label, psych = "Bearish", "Uncertainty"
    else:
        label, psych = "Neutral", "Neutral"

    name = ci.get("name", data.get("ticker"))
    trend = analysis.get("trend", "sideways")
    val   = analysis.get("valuation", "fairly valued")
    m3    = d.get("momentum_3m", 0) or 0

    return {
        "sentiment_score":   score,
        "sentiment_label":   label,
        "market_psychology": psych,
        "key_drivers":       drivers[:4],
        "bull_case": {
            "headline":  f"{name} could outperform if growth momentum continues",
            "arguments": [
                f"3-month momentum of {m3:.1f}% signals buying interest",
                f"Analysts classify valuation as '{val}'",
                "Strong brand and sector position could attract institutional buyers",
            ],
        },
        "bear_case": {
            "headline":  f"{name} faces headwinds if macro conditions deteriorate",
            "arguments": [
                f"Current {trend.lower()} trend may reverse under macro pressure",
                "Rising interest rates compress growth stock valuations",
                "Competition and margin pressure remain ongoing concerns",
            ],
        },
        "overall_narrative": (
            f"{name} is currently in a {trend.lower()} phase with {label.lower()} "
            f"market sentiment. Investors should monitor upcoming earnings and macro signals."
        ),
    }
