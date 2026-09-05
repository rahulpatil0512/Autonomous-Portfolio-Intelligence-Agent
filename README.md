# Autonomous Portfolio Intelligence Agent

Type a company name. Get back a full BUY / HOLD / SELL investment analysis — live market data, quantitative risk scoring, a bull-vs-bear sentiment debate, and a plain-English verdict — in a few seconds, with zero finance jargon required.

```
$ python main.py Tesla

📊 Tesla, Inc. (TSLA) — NASDAQ
Price $245.50 | P/E 62.3 | 1M Return +8.40% | Volatility 52.1%

🟢 BULL: AI + energy diversification justifies the premium
🔴 BEAR: P/E of 62 leaves zero margin for earnings misses

FINAL DECISION: HOLD · Confidence: 68%
Reason: Strong uptrend offset by stretched valuation
```

## Why this exists

Most "AI stock analyzer" demos either fake the data or need a ticker symbol and a finance degree to use. This one takes a plain company name ("Tesla", "SAP", "Goldman Sachs"), resolves it to the right exchange, pulls real live market data, and runs it through a 4-agent pipeline that separates the parts that shouldn't be guessed (price, volatility, trend — pulled from real market data) from the parts that benefit from language reasoning (sentiment synthesis, bull/bear framing, plain-English explanation).

Every agent also has a rule-based fallback with quantitative scoring, so **the whole pipeline runs and produces real results even with zero API keys.**

## Architecture

```
"Tesla" ──▶ Resolver ──▶ Data Agent ──▶ Analysis Agent ──▶ Sentiment Agent ──▶ Decision Agent ──▶ Report
            (name→ticker,  (live price,   (trend, valuation,  (news sentiment,   (BUY/HOLD/SELL,
             70+ company    fundamentals,   risk score,         bull/bear case,    confidence,
             map + yfinance volatility,     pattern detection;   market psychology; reasoning,
             fallback)      news; no LLM)   Gemini)              Claude)            risk note; Claude)
```

| Agent | Model | Job |
|---|---|---|
| Data | — (pure data, no LLM) | Live price, fundamentals, volatility, momentum, news via `yfinance` |
| Analysis | Gemini 1.5 Flash | Trend direction, valuation classification, 0–10 risk score, pattern detection |
| Sentiment | Claude | News sentiment, market psychology, bull-case vs. bear-case debate |
| Decision | Claude | Synthesizes all signals into a BUY/HOLD/SELL verdict with confidence % and reasoning |

Company resolution covers 70+ major global names out of the box (US tech, finance, and international — SAP, Siemens, Toyota, Samsung, Alibaba, etc.) with a `yfinance` search fallback for anything else.

## Tech stack

`Python` · `FastAPI` · `yfinance` · Claude (Anthropic) · Gemini · OpenAI (optional) · CLI + REST API

## Quick start

```bash
git clone <this-repo> && cd portfolio-agent
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # add a Gemini key (free tier) to unlock full LLM analysis — or skip entirely

python main.py Tesla                 # formatted terminal report
python main.py Tesla --json          # raw JSON
uvicorn api:app --reload --port 8000 # or run it as an API — see /docs
```

No API keys? The system still runs end-to-end: every agent falls back to rule-based quantitative scoring.

<details>
<summary><b>API reference</b> (endpoints, request/response shapes, LLM configuration)</summary>

**`POST /analyze`**
```json
// request
{"query": "Tesla"}
// response (abridged)
{
  "metadata": {"ticker": "TSLA", "company_name": "Tesla, Inc.", "exchange": "NASDAQ"},
  "snapshot": {"current_price": "$245.50", "pe_ratio": "62.30", "volatility": "52.10%"},
  "analysis": {"trend": "Uptrend", "valuation": "Overvalued", "risk_score": 7.2},
  "sentiment": {"label": "Bullish", "bull_case": {...}, "bear_case": {...}},
  "decision": {"verdict": "HOLD", "confidence": 68, "primary_reason": "..."}
}
```

**`GET /suggest?q=app`** — autocomplete for company names.
**`GET /health`** — service status.

**Switching LLM providers** — edit `config.py`:
```python
AGENT_LLM_MAP = {"analysis": "gemini", "sentiment": "claude", "decision": "claude"}
```
Set all three to `"gemini"` to run entirely on the free tier.

</details>

## Disclaimer

Built as a personal/portfolio project to demonstrate a multi-agent LLM pipeline over real financial data. Not financial advice — no warranty on accuracy, and nothing here should inform actual investment decisions.
