# 📊 Autonomous Portfolio Intelligence Agent

> Type a company name. Get a complete AI-powered investment analysis in seconds.  
> No financial knowledge required.

---

## What Does This Do?

You type **"Tesla"** or **"Apple"** or **"SAP"** — and the system:

1. Identifies the company and maps it to the correct stock ticker
2. Fetches live market data (price, P/E, momentum, volatility, news)
3. Runs it through a 4-agent AI pipeline
4. Returns a structured **BUY / HOLD / SELL** decision with confidence score, reasoning, risk note, and a plain-English explanation

No tickers. No finance jargon. Just a company name.

---

## Architecture

```
User types: "Tesla"
      │
      ▼
┌──────────────────────────────┐
│  RESOLVER                    │  "Tesla" → TSLA (NASDAQ)
│  utils/resolver.py           │  Built-in map of 70+ companies
│                              │  + yfinance search fallback
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  DATA AGENT                  │  Live price, history, fundamentals
│  agents/data_agent.py        │  Volatility, momentum, liquidity
│  LLM: None (pure data)       │  Recent news headlines
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  ANALYSIS AGENT              │  Trend detection (up/down/sideways)
│  agents/analysis_agent.py    │  Valuation classification
│  LLM: Gemini (free tier)     │  Risk score 0–10, pattern detection
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  SENTIMENT AGENT             │  News sentiment analysis
│  agents/sentiment_agent.py   │  Market psychology (fear/hype/optimism)
│  LLM: Claude (Anthropic)     │  Bull case vs Bear case debate
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  DECISION AGENT              │  Synthesises all signals
│  agents/decision_agent.py    │  BUY / HOLD / SELL
│  LLM: Claude (Anthropic)     │  Confidence %, reasoning, risk note
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  OUTPUT                      │  Clean JSON (API) or formatted
│  api.py  /  main.py          │  terminal report (CLI)
└──────────────────────────────┘
```

Every agent has a **rule-based fallback** — the system runs fully without any API keys.

---

## Project Structure

```
portfolio-agent/
│
├── agents/
│   ├── data_agent.py         ← fetches all market data (no LLM)
│   ├── analysis_agent.py     ← trend, valuation, risk (Gemini)
│   ├── sentiment_agent.py    ← sentiment + bull/bear debate (Claude)
│   └── decision_agent.py     ← final BUY/HOLD/SELL decision (Claude)
│
├── utils/
│   ├── resolver.py           ← converts "Tesla" → TSLA
│   ├── suggestions.py        ← autocomplete for UI
│   ├── finance.py            ← yfinance data wrapper
│   ├── news.py               ← news fetching
│   └── llm.py                ← unified OpenAI / Gemini / Claude wrapper
│
├── api.py                    ← FastAPI server (POST /analyze, GET /suggest)
├── main.py                   ← CLI entry point
├── config.py                 ← LLM routing, model names, debug flag
├── requirements.txt
├── .env.example              ← copy this to .env and add your keys
├── LOVABLE_UI_PROMPT.md      ← paste into Lovable to build the frontend
└── README.md
```

---

## Setup — Step by Step

### Step 1 — Get the project folder

Unzip the downloaded file and open a terminal (PowerShell on Windows, Terminal on Mac/Linux) inside the project folder:

```powershell
cd path\to\portfolio-agent        # Windows PowerShell
```
```bash
cd path/to/portfolio-agent        # Mac / Linux
```

---

### Step 2 — Create a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**Mac / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should now see `(venv)` at the start of your terminal line. This confirms the environment is active. Always activate it before running the project.

---

### Step 3 — Install all dependencies

```bash
pip install python-dotenv fastapi uvicorn pydantic yfinance pandas requests anthropic openai google-generativeai
```

Or using the requirements file:
```bash
pip install -r requirements.txt
```

**Verify everything installed correctly:**
```bash
python -c "import dotenv, fastapi, yfinance, pandas, requests; print('All dependencies OK')"
```

You should see: `All dependencies OK`

---

### Step 4 — Configure API keys

**Windows:**
```powershell
copy .env.example .env
```

**Mac / Linux:**
```bash
cp .env.example .env
```

Open `.env` in any text editor and fill in your keys:

```env
ANTHROPIC_API_KEY=sk-ant-your-key-here
GEMINI_API_KEY=AIza-your-key-here
OPENAI_API_KEY=sk-your-key-here
DEBUG=false
```

#### Where to get each key:

| Key | Link | Cost |
|-----|------|------|
| `ANTHROPIC_API_KEY` | https://console.anthropic.com → Settings → API Keys | ~$0.003 per analysis |
| `GEMINI_API_KEY` | https://aistudio.google.com/app/apikey | **Free** (15 req/min) |
| `OPENAI_API_KEY` | https://platform.openai.com/api-keys | Optional — not used by default |

> **No API keys?** That is completely fine. Every agent has a built-in rule-based fallback that uses quantitative scoring. The system produces real results with no keys at all — add Gemini first since it is free.

---

## Running the System

### Option A — Command Line (CLI)

```bash
# Analyse any company by name
python main.py Tesla

# More examples
python main.py Apple
python main.py "Goldman Sachs"
python main.py SAP
python main.py NVIDIA

# Enable detailed logs (useful for debugging)
python main.py Tesla --debug

# Output raw JSON instead of formatted report
python main.py Tesla --json

# Save the JSON report to a file
python main.py Tesla --json > tesla_report.json
```

**Example output:**
```
  🔍 Analysing: 'Tesla' ...
  ✓ Resolved → Tesla, Inc. (TSLA) on NASDAQ
  ⚙  Fetching market data ...
  ⚙  Running quantitative analysis ...
  ⚙  Analysing sentiment & debate ...
  ⚙  Generating investment decision ...

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  📊 Tesla, Inc.  (TSLA)  —  NASDAQ
  Consumer Cyclical › Auto Manufacturers › United States
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  MARKET SNAPSHOT
  Price       $ 245.50            52W High   $480.14
  Market Cap  $782.10B            52W Low    $138.80
  P/E Ratio   62.3                Beta       2.31
  1M Return   +8.40%              Volatility 52.1%
  3M Return   +12.10%

  QUANTITATIVE ANALYSIS
  Trend       Uptrend (Moderate)
  Valuation   Overvalued
  Risk        High (7.2/10)
  Patterns    Near 52-week high — potential resistance

  SENTIMENT & NARRATIVE
  Sentiment   Bullish  |  Mood: Optimism

  🟢 BULL CASE: AI + energy diversification justifies the premium
     • Strong delivery numbers beat analyst estimates
     • Energy segment growing faster than auto division
     • Full Self-Driving progress attracts long-term investors

  🔴 BEAR CASE: Valuation demands flawless execution every quarter
     • P/E of 62 leaves zero margin for earnings misses
     • Competition from BYD and legacy automakers intensifying
     • Margin compression as EV price wars continue

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  FINAL DECISION:    HOLD    Confidence: 68%
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Horizon     Medium-term (3–6 months)
  Reason      Strong uptrend offset by stretched valuation
              • Positive momentum across 1M and 3M timeframes
              • Wall Street consensus: Buy

  ⚠  Risk:   High volatility (52%) could amplify any macro correction
  📈 Target:  Analyst consensus implies +10.0% from current price

  TL;DR:  Tesla is trending upward with positive sentiment but trades
          at a significant premium. Suitable for medium-term holders
          who can tolerate high volatility.

  Analysis completed in 4.2s
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

### Option B — API Server

Start the server:
```bash
uvicorn api:app --reload --port 8000
```

The API is now running. Open your browser and go to:

- **Interactive docs:** http://localhost:8000/docs
- **Health check:** http://localhost:8000/health

---

## API Reference

### POST /analyze

Run the full analysis pipeline for any company.

**Windows PowerShell:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/analyze" `
  -Method POST `
  -ContentType "application/json" `
  -Body '{"query": "Tesla"}'
```

**Mac / Linux (curl):**
```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"query": "Tesla"}'
```

**Response structure:**
```json
{
  "status": "success",
  "metadata": {
    "ticker": "TSLA",
    "company_name": "Tesla, Inc.",
    "exchange": "NASDAQ",
    "sector": "Consumer Cyclical",
    "analysis_time_seconds": 4.2
  },
  "snapshot": {
    "current_price": "$ 245.50",
    "market_cap": "$782.10B",
    "pe_ratio": "62.30",
    "beta": "2.31",
    "momentum_1m": "+8.40%",
    "momentum_3m": "+12.10%",
    "volatility": "52.10%",
    "52w_high": "$480.14",
    "52w_low": "$138.80"
  },
  "analysis": {
    "trend": "Uptrend",
    "trend_strength": "Moderate",
    "valuation": "Overvalued",
    "risk_score": 7.2,
    "risk_label": "High",
    "patterns": ["Near 52-week high — potential resistance"]
  },
  "sentiment": {
    "label": "Bullish",
    "score": 0.6,
    "market_psychology": "Optimism",
    "bull_case": { "headline": "...", "arguments": ["..."] },
    "bear_case":  { "headline": "...", "arguments": ["..."] }
  },
  "decision": {
    "verdict": "HOLD",
    "confidence": 68,
    "time_horizon": "Medium-term (3–6 months)",
    "primary_reason": "Strong uptrend offset by stretched valuation",
    "supporting_reasons": ["Positive momentum across 1M/3M", "Wall St consensus: Buy"],
    "biggest_risk": "High volatility (52%) could amplify any correction",
    "price_target_note": "Analyst target implies +10.0% upside",
    "summary_for_layperson": "Tesla is trending up with positive sentiment..."
  }
}
```

---

### GET /suggest — Autocomplete

```bash
curl "http://localhost:8000/suggest?q=app"
```

```json
{
  "suggestions": [
    { "name": "Apple Inc.", "ticker": "AAPL", "exchange": "NASDAQ" }
  ]
}
```

---

### GET /health

```bash
curl "http://localhost:8000/health"
```

```json
{ "status": "ok", "service": "portfolio-intelligence-agent" }
```

---

## LLM Configuration

Edit `config.py` to change which AI model powers each agent:

```python
AGENT_LLM_MAP = {
    "analysis":  "gemini",   # change to "openai" or "claude"
    "sentiment": "claude",   # change to "gemini" or "openai"
    "decision":  "claude",   # change to "gemini" or "openai"
}
```

| Agent | Default | Why | Free? |
|---|---|---|---|
| Analysis | Gemini 1.5 Flash | Fast, structured, free tier | ✅ Yes |
| Sentiment | Claude Sonnet | Best at tone and nuanced narrative | ❌ Paid |
| Decision | Claude Sonnet | Best multi-signal synthesis | ❌ Paid |

To use only free models, set all three to `"gemini"`.

---

## Supported Companies

The resolver includes 70+ major global companies with instant lookup. It also queries yfinance live for any company not in the built-in list.

**US Tech:** Apple, Microsoft, Google, Amazon, Meta, Tesla, NVIDIA, Netflix, Intel, AMD, Adobe, Salesforce, Oracle, IBM, Shopify, PayPal, Uber, Airbnb, Spotify, Zoom, Palantir, CrowdStrike, Snowflake, Coinbase, ARM

**US Finance:** JPMorgan, Goldman Sachs, Morgan Stanley, Bank of America, Visa, Mastercard, BlackRock, Berkshire Hathaway

**Europe / Global:** SAP, Siemens, Volkswagen, BMW, Mercedes, Shell, BP, ASML, LVMH, Nestlé, Novartis, Roche, Samsung, Toyota, Sony, Alibaba, Tencent, Baidu

**Energy / Consumer:** ExxonMobil, Chevron, Pfizer, Moderna, Walmart, Costco, McDonald's, Coca-Cola, PepsiCo, Disney, Boeing

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'dotenv'`**
```bash
pip install python-dotenv
```

**`ModuleNotFoundError: No module named 'X'`**

Install everything in one command:
```bash
pip install python-dotenv fastapi uvicorn pydantic yfinance pandas requests anthropic openai google-generativeai
```

**`(venv)` not appearing in my terminal**

You need to activate the virtual environment first:
```powershell
venv\Scripts\activate          # Windows
```
```bash
source venv/bin/activate       # Mac / Linux
```

**Price shows as N/A or None**

This happens when yfinance cannot reach the internet (corporate VPNs, firewalls). The analysis still runs using any data it can retrieve. Try disabling your VPN or using a different network.

**Port 8000 already in use**
```bash
uvicorn api:app --reload --port 8001
```

**`LLM call failed` in output**

Your API key is missing, invalid, or over quota. Open `.env` and check your keys. The system will automatically use rule-based fallbacks — analysis will still be produced.

---

## Connecting the Frontend (Lovable)

1. Open [lovable.dev](https://lovable.dev) and create a new project
2. Open `LOVABLE_UI_PROMPT.md` from this project folder
3. Copy the entire file contents and paste into Lovable
4. Make sure your backend is running: `uvicorn api:app --reload --port 8000`
5. The frontend connects automatically — no changes needed


---

## Disclaimer

This tool is for **educational and research purposes only**. It does not constitute financial advice. Past performance does not guarantee future results. Always conduct your own research and consult a qualified financial advisor before making any investment decisions.
