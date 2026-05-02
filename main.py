"""
main.py — CLI entry point for the Portfolio Intelligence Agent.

Usage:
  python main.py "Tesla"
  python main.py "Apple" --debug
  python main.py "SAP" --json
"""

import sys
import json
import argparse
import logging
import time

# ─────────────────────────────────────────────
# ARG PARSING (before any imports that read config)
# ─────────────────────────────────────────────

parser = argparse.ArgumentParser(
    description="Autonomous Portfolio Intelligence Agent — CLI",
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog="""
Examples:
  python main.py Tesla
  python main.py "Apple" --debug
  python main.py SAP --json > report.json
    """,
)
parser.add_argument("query", nargs="?", help="Company name or ticker (e.g. Tesla, AAPL)")
parser.add_argument("--debug", action="store_true", help="Enable verbose logging")
parser.add_argument("--json",  action="store_true", help="Output raw JSON instead of pretty print")
args = parser.parse_args()

# Inject debug flag before config is loaded
if args.debug:
    import os
    os.environ["DEBUG"] = "true"

# ─────────────────────────────────────────────
# LOGGING
# ─────────────────────────────────────────────

from config import DEBUG

logging.basicConfig(
    level=logging.DEBUG if (DEBUG or args.debug) else logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)

# ─────────────────────────────────────────────
# IMPORTS
# ─────────────────────────────────────────────

from utils.resolver import resolve_company_to_ticker, get_suggestions, CompanyNotFoundError
import agents.data_agent      as data_agent
import agents.analysis_agent  as analysis_agent
import agents.sentiment_agent as sentiment_agent
import agents.decision_agent  as decision_agent

# ─────────────────────────────────────────────
# COLOURS (ANSI)
# ─────────────────────────────────────────────

def c(text, code): return f"\033[{code}m{text}\033[0m"

GREEN  = lambda t: c(t, "92")
RED    = lambda t: c(t, "91")
YELLOW = lambda t: c(t, "93")
CYAN   = lambda t: c(t, "96")
BOLD   = lambda t: c(t, "1")
DIM    = lambda t: c(t, "2")
WHITE  = lambda t: c(t, "97")

DECISION_COLOR = {"BUY": GREEN, "SELL": RED, "HOLD": YELLOW}

# ─────────────────────────────────────────────
# PRETTY PRINTER
# ─────────────────────────────────────────────

def print_report(result: dict):
    m  = result.get("metadata", {})
    s  = result.get("snapshot", {})
    a  = result.get("analysis", {})
    se = result.get("sentiment", {})
    de = result.get("decision", {})

    verdict = de.get("verdict", "?")
    color   = DECISION_COLOR.get(verdict, WHITE)

    print()
    print(BOLD("━" * 62))
    print(BOLD(f"  📊 {m.get('company_name')}  ({m.get('ticker')})  —  {m.get('exchange')}"))
    print(DIM(f"  {m.get('sector')} › {m.get('industry')} › {m.get('country')}"))
    print(BOLD("━" * 62))

    # ── Snapshot ─────────────────────────────
    print()
    print(BOLD("  MARKET SNAPSHOT"))
    print(f"  Price       {WHITE(s.get('current_price', 'N/A')):<20}  52W High   {s.get('52w_high')}")
    print(f"  Market Cap  {s.get('market_cap'):<20}  52W Low    {s.get('52w_low')}")
    print(f"  P/E Ratio   {s.get('pe_ratio'):<20}  Beta       {s.get('beta')}")
    print(f"  Fwd P/E     {s.get('forward_pe'):<20}  Dividend   {s.get('dividend_yield')}")
    print(f"  1M Return   {s.get('momentum_1m'):<20}  Volatility {s.get('volatility')}")
    print(f"  3M Return   {s.get('momentum_3m')}")

    # ── Analysis ─────────────────────────────
    print()
    print(BOLD("  QUANTITATIVE ANALYSIS"))
    trend_str = f"{a.get('trend', 'N/A')} ({a.get('trend_strength', '')})"
    print(f"  Trend       {CYAN(trend_str)}")
    print(f"  Valuation   {a.get('valuation', 'N/A')}")
    print(f"  Risk        {a.get('risk_label', 'N/A')} ({a.get('risk_score')}/10)")
    if a.get("patterns"):
        print(f"  Patterns    " + DIM(a["patterns"][0]))
        for p in a["patterns"][1:]:
            print(f"              " + DIM(p))
    if a.get("key_metrics_summary"):
        print(f"  Summary     {DIM(a['key_metrics_summary'])}")

    # ── Sentiment ─────────────────────────────
    print()
    print(BOLD("  SENTIMENT & NARRATIVE"))
    sent_label = se.get("label", "N/A")
    sent_color = GREEN if "Bull" in str(sent_label) else (RED if "Bear" in str(sent_label) else WHITE)
    print(f"  Sentiment   {sent_color(sent_label)}  |  Mood: {se.get('market_psychology', 'N/A')}")
    if se.get("overall_narrative"):
        _wrap_print("  Narrative   ", se["overall_narrative"])

    bull = se.get("bull_case", {})
    bear = se.get("bear_case", {})
    if bull.get("headline"):
        print()
        print(GREEN("  🟢 BULL CASE:") + f" {bull['headline']}")
        for arg in bull.get("arguments", []):
            print(f"     • {arg}")
    if bear.get("headline"):
        print()
        print(RED("  🔴 BEAR CASE:") + f" {bear['headline']}")
        for arg in bear.get("arguments", []):
            print(f"     • {arg}")

    # ── Decision ─────────────────────────────
    print()
    print(BOLD("━" * 62))
    print(BOLD(f"  FINAL DECISION:  ") + color(BOLD(f"  {verdict}  ")) + f"  Confidence: {de.get('confidence')}%")
    print(BOLD("━" * 62))
    print(f"  Horizon     {de.get('time_horizon', 'N/A')}")
    if de.get("primary_reason"):
        _wrap_print("  Reason      ", de["primary_reason"])
    for r in de.get("supporting_reasons", []):
        print(f"              • {r}")
    if de.get("biggest_risk"):
        print()
        print(YELLOW(f"  ⚠  Risk:  ") + de["biggest_risk"])
    if de.get("price_target_note"):
        print(f"  📈 Target:  {de['price_target_note']}")
    if de.get("summary_for_layperson"):
        print()
        _wrap_print("  TL;DR:  ", de["summary_for_layperson"])

    # ── News ─────────────────────────────────
    news = result.get("news_headlines", [])
    if news:
        print()
        print(BOLD("  RECENT NEWS"))
        for item in news[:4]:
            pub  = item.get("publisher", "")
            title = item.get("title", "")[:72]
            print(f"  [{pub[:18]:<18}]  {title}")

    print()
    print(DIM(f"  Analysis completed in {m.get('analysis_time_seconds')}s"))
    print(BOLD("━" * 62))
    print()


def _wrap_print(prefix, text, width=70):
    """Print long text with consistent indentation."""
    indent = " " * len(prefix)
    words  = text.split()
    line   = prefix
    first  = True
    for word in words:
        if len(line) + len(word) + 1 > width and not first:
            print(line)
            line = indent + word
        else:
            line = (line + " " + word) if not first else (line + word)
        first = False
    if line.strip():
        print(line)


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    query = args.query
    if not query:
        print(BOLD("\n  Autonomous Portfolio Intelligence Agent"))
        print(DIM("  Usage: python main.py <company name>"))
        print(DIM("  Example: python main.py Tesla"))
        print(DIM("  Example: python main.py Apple --debug"))
        print(DIM("  Example: python main.py SAP --json\n"))
        sys.exit(0)

    if not args.json:
        print(BOLD(f"\n  🔍 Analysing: '{query}' ..."))

    start = time.time()

    # ── Resolve ───────────────────────────────
    try:
        resolved = resolve_company_to_ticker(query)
    except CompanyNotFoundError as e:
        print(RED(f"\n  ✗ Company not found: '{query}'"))
        if e.suggestions:
            print(YELLOW("  Did you mean:"))
            for s in e.suggestions:
                print(f"    • {s['name']} ({s['ticker']}) — {s['exchange']}")
        print()
        sys.exit(1)

    if not args.json:
        print(DIM(f"  ✓ Resolved → {resolved.name} ({resolved.ticker}) on {resolved.exchange}"))

    if resolved.ticker == "N/A":
        print(YELLOW(f"\n  {resolved.name} is private and not publicly traded.\n"))
        sys.exit(0)

    # ── Pipeline ──────────────────────────────
    if not args.json:
        print(DIM("  ⚙  Fetching market data ..."))
    data = data_agent.run(resolved.ticker, resolved.name)

    if not args.json:
        print(DIM("  ⚙  Running quantitative analysis ..."))
    analysis = analysis_agent.run(data)

    if not args.json:
        print(DIM("  ⚙  Analysing sentiment & debate ..."))
    sentiment = sentiment_agent.run(data, analysis)

    if not args.json:
        print(DIM("  ⚙  Generating investment decision ..."))
    decision = decision_agent.run(data, analysis, sentiment)

    elapsed = round(time.time() - start, 2)

    # ── Output ────────────────────────────────
    from api import _build_response

    # Create a simple namespace for resolved
    class R:
        ticker   = resolved.ticker
        name     = resolved.name
        exchange = resolved.exchange

    result = _build_response(query, R(), data, analysis, sentiment, decision, elapsed)

    if args.json:
        print(json.dumps(result, indent=2, default=str))
    else:
        print_report(result)


if __name__ == "__main__":
    main()
