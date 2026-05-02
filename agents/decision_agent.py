"""
agents/decision_agent.py — The Decision Agent.

Responsibilities:
  - Synthesise outputs from analysis + sentiment agents
  - Weigh quantitative signals vs qualitative narrative
  - Output: BUY / HOLD / SELL + confidence + reasoning + risk note

LLM: Claude (claude-sonnet-4) — strongest at multi-signal reasoning
     and producing well-calibrated, explainable decisions.
     → Get key: https://console.anthropic.com/
     → Set: ANTHROPIC_API_KEY=sk-ant-...

Falls back to a weighted scoring model if API key missing.
"""

import logging
from config import AGENT_LLM_MAP
from utils.llm import call_llm, parse_llm_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are the Chief Investment Officer of a systematic hedge fund.
Your job: synthesise analyst reports and make a final investment decision.

Rules:
- Be decisive. Never hedge every statement.
- Ground every claim in the data provided.
- Confidence must reflect genuine signal strength, not false certainty.
- Flag the single biggest risk clearly.

CRITICAL: Respond ONLY with valid JSON. No markdown, no preamble.

JSON format:
{
  "decision":    "BUY" | "HOLD" | "SELL",
  "confidence":  <integer 0–100>,
  "time_horizon": "Short-term (weeks)" | "Medium-term (3–6 months)" | "Long-term (1+ year)",
  "primary_reason": <one strong sentence — the #1 reason for this decision>,
  "supporting_reasons": [<string>, <string>, <string>],
  "biggest_risk": <one sentence — the most important risk to monitor>,
  "price_target_note": <one sentence about upside/downside potential or null>,
  "summary_for_layperson": <2–3 sentence plain-English explanation a non-investor can understand>
}
""".strip()


def run(data: dict, analysis: dict, sentiment: dict) -> dict:
    """
    Run the decision agent.

    Args:
        data:      Output from data_agent.run()
        analysis:  Output from analysis_agent.run()
        sentiment: Output from sentiment_agent.run()

    Returns:
        dict with decision, confidence, reasoning, risk note
    """
    logger.info("[DecisionAgent] Generating final investment decision")

    user_prompt = _build_prompt(data, analysis, sentiment)
    provider    = AGENT_LLM_MAP["decision"]

    try:
        raw    = call_llm(provider, SYSTEM_PROMPT, user_prompt)
        result = parse_llm_json(raw)
        if "raw" in result or "error" in result:
            logger.warning("[DecisionAgent] LLM JSON parse failed, using rule-based fallback")
            result = _rule_based_decision(data, analysis, sentiment)
    except Exception as e:
        logger.warning(f"[DecisionAgent] LLM call failed ({e}), using rule-based fallback")
        result = _rule_based_decision(data, analysis, sentiment)

    logger.info(
        f"[DecisionAgent] Decision={result.get('decision')}, "
        f"Confidence={result.get('confidence')}%"
    )
    return result


# ─────────────────────────────────────────────
# PROMPT BUILDER
# ─────────────────────────────────────────────

def _build_prompt(data: dict, analysis: dict, sentiment: dict) -> str:
    ci   = data.get("company_info", {})
    p    = data.get("price", {})
    f    = data.get("fundamentals", {})
    d    = data.get("derived", {})
    bull = sentiment.get("bull_case", {})
    bear = sentiment.get("bear_case", {})

    analyst_rec = f.get("recommendation")
    rec_text = {1: "Strong Buy", 2: "Buy", 3: "Hold", 4: "Sell", 5: "Strong Sell"}.get(
        round(analyst_rec) if analyst_rec else None, "N/A"
    )

    bull_args = "\n".join(f"  • {a}" for a in bull.get("arguments", []))
    bear_args = "\n".join(f"  • {a}" for a in bear.get("arguments", []))

    return f"""
Make a final investment decision for:

COMPANY: {ci.get('name')} ({data.get('ticker')})
Sector: {ci.get('sector')} | {ci.get('industry')} | {ci.get('country')}

═══ QUANTITATIVE SIGNALS ═══
  Current Price:    {p.get('current')} {p.get('currency')}
  Analyst Target:   {f.get('analyst_target')} | Wall St Consensus: {rec_text}
  52W Range:        {p.get('52w_low')} – {p.get('52w_high')}
  vs 52W High:      {d.get('price_vs_52w_high')}%

  Trend:            {analysis.get('trend')} ({analysis.get('trend_strength')})
  1M Momentum:      {d.get('momentum_1m')}%
  3M Momentum:      {d.get('momentum_3m')}%
  Volatility:       {d.get('volatility')}% annualised

  Valuation:        {analysis.get('valuation')}
  P/E:              {f.get('pe_ratio')} | Forward P/E: {f.get('forward_pe')}
  Beta:             {f.get('beta')}
  Risk Score:       {analysis.get('risk_score')}/10 ({analysis.get('risk_label')})

  Profit Margin:    {f.get('profit_margins')}
  ROE:              {f.get('return_on_equity')}
  Free Cashflow:    {f.get('free_cashflow')}
  Debt/Equity:      {f.get('debt_to_equity')}

═══ SENTIMENT SIGNALS ═══
  Sentiment:        {sentiment.get('sentiment_label')} (score: {sentiment.get('sentiment_score')})
  Market Mood:      {sentiment.get('market_psychology')}
  Narrative:        {sentiment.get('overall_narrative')}

═══ BULL CASE ═══
  {bull.get('headline')}
{bull_args}

═══ BEAR CASE ═══
  {bear.get('headline')}
{bear_args}

═══ ANALYST PATTERNS ═══
{chr(10).join(f"  • {p}" for p in analysis.get("patterns", [])) or "  None detected"}

Based on ALL signals above, give your final decision.
""".strip()


# ─────────────────────────────────────────────
# RULE-BASED FALLBACK
# ─────────────────────────────────────────────

def _rule_based_decision(data: dict, analysis: dict, sentiment: dict) -> dict:
    """
    Weighted scoring model — no LLM needed.
    Score range: -10 (strong sell) to +10 (strong buy)
    """
    score = 0.0
    reasons = []

    ci   = data.get("company_info", {})
    d    = data.get("derived", {})
    f    = data.get("fundamentals", {})
    name = ci.get("name", data.get("ticker", ""))

    # ── Trend (weight: 3) ────────────────────
    trend = analysis.get("trend", "Sideways")
    strength = analysis.get("trend_strength", "Weak")
    multiplier = 1.5 if strength == "Strong" else (1.0 if strength == "Moderate" else 0.5)
    if trend == "Uptrend":
        score += 2 * multiplier
        reasons.append(f"{strength} uptrend in price action")
    elif trend == "Downtrend":
        score -= 2 * multiplier
        reasons.append(f"{strength} downtrend — negative price momentum")

    # ── Momentum (weight: 2) ─────────────────
    m1 = d.get("momentum_1m") or 0
    m3 = d.get("momentum_3m") or 0
    mom_avg = (m1 + m3) / 2
    score += max(-2, min(2, mom_avg / 10))
    if mom_avg > 5:
        reasons.append(f"Positive momentum ({m1:.1f}% / {m3:.1f}% over 1M/3M)")

    # ── Valuation (weight: 2) ────────────────
    valuation = analysis.get("valuation", "Fairly Valued")
    if valuation == "Undervalued":
        score += 2
        reasons.append("Stock appears undervalued relative to fundamentals")
    elif valuation == "Overvalued":
        score -= 1.5
        reasons.append("Elevated valuation may limit upside")

    # ── Sentiment (weight: 2) ────────────────
    sent_score = sentiment.get("sentiment_score") or 0
    score += sent_score * 2
    label = sentiment.get("sentiment_label", "Neutral")
    if abs(sent_score) > 0.2:
        reasons.append(f"Market sentiment: {label}")

    # ── Risk penalty ─────────────────────────
    risk = analysis.get("risk_score") or 5
    if risk > 7:
        score -= 1
        reasons.append(f"High risk score ({risk}/10) warrants caution")

    # ── Wall St consensus ────────────────────
    rec = f.get("recommendation")
    if rec:
        if rec <= 2.0:
            score += 1
            reasons.append("Wall Street consensus: Buy")
        elif rec >= 4.0:
            score -= 1
            reasons.append("Wall Street consensus: Sell")

    # ── Map score → decision ─────────────────
    if score >= 3:
        decision = "BUY"
    elif score <= -2:
        decision = "SELL"
    else:
        decision = "HOLD"

    confidence = min(95, max(30, int(abs(score) / 6 * 100)))

    # ── Time horizon ─────────────────────────
    vol = d.get("volatility") or 20
    if vol > 40:
        horizon = "Short-term (weeks)"
    elif trend in ("Uptrend", "Downtrend") and strength == "Strong":
        horizon = "Medium-term (3–6 months)"
    else:
        horizon = "Long-term (1+ year)"

    target = f.get("analyst_target")
    current = data.get("price", {}).get("current")
    if target and current:
        upside = round((target / current - 1) * 100, 1)
        price_note = f"Analyst consensus target implies {upside:+.1f}% from current price"
    else:
        price_note = None

    return {
        "decision":    decision,
        "confidence":  confidence,
        "time_horizon": horizon,
        "primary_reason": reasons[0] if reasons else "Mixed signals across all indicators",
        "supporting_reasons": reasons[1:4],
        "biggest_risk": (
            f"Volatility ({vol:.0f}% annualised) and macro sensitivity "
            f"(beta {f.get('beta', 'N/A')}) could amplify drawdowns"
        ),
        "price_target_note": price_note,
        "summary_for_layperson": (
            f"Based on the data, the recommendation for {name} is to {decision}. "
            f"The stock is showing a {trend.lower()} with {label.lower()} sentiment. "
            f"This comes with {analysis.get('risk_label', 'moderate').lower()} risk."
        ),
    }
