# Lovable UI Prompt — Autonomous Portfolio Intelligence Agent

Paste everything below this line into Lovable:

---

Build a clean, modern, single-page React app called **Portfolio Intelligence Agent**.

## Core Purpose
The user types a company name (e.g. "Tesla", "Apple", "SAP") and receives a full AI-generated investment analysis with a BUY / HOLD / SELL decision.

---

## Tech Stack (use exactly)
- React + TypeScript
- Tailwind CSS (dark theme preferred — slate-900 background)
- shadcn/ui components
- fetch() for API calls (no extra HTTP libraries)
- No auth, no routing — single page

---

## Backend API (already built — connect to it)

**Base URL:** `http://localhost:8000`

### 1. Autocomplete
```
GET /suggest?q={partialQuery}
Response: { "suggestions": [ { "name": "Tesla, Inc.", "ticker": "TSLA", "exchange": "NASDAQ" } ] }
```

### 2. Full Analysis
```
POST /analyze
Content-Type: application/json
Body: { "query": "Tesla" }

Response shape:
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
    "forward_pe": "50.10",
    "beta": "2.31",
    "dividend_yield": "None",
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
    "patterns": ["Near 52-week high — potential resistance"],
    "key_metrics_summary": "1M momentum: 8.4%, 3M: 12.1%. P/E: 62.3."
  },
  "sentiment": {
    "label": "Bullish",
    "score": 0.6,
    "market_psychology": "Optimism",
    "key_drivers": ["Positive: Tesla beats delivery estimates"],
    "overall_narrative": "Tesla is showing strong momentum...",
    "bull_case": {
      "headline": "AI + energy diversification justifies premium",
      "arguments": ["Strong delivery numbers", "Energy segment growing", "FSD progress"]
    },
    "bear_case": {
      "headline": "Valuation demands flawless execution",
      "arguments": ["P/E of 62 leaves no room for misses", "Competition intensifying", "Margin pressure"]
    }
  },
  "decision": {
    "verdict": "BUY",
    "confidence": 72,
    "time_horizon": "Medium-term (3–6 months)",
    "primary_reason": "Strong uptrend with bullish sentiment supports entry",
    "supporting_reasons": ["Momentum positive across 1M and 3M", "Analyst consensus: Buy"],
    "biggest_risk": "High volatility (52%) could amplify any macro correction",
    "price_target_note": "Analyst consensus target implies +10.0% from current price",
    "summary_for_layperson": "Tesla looks good right now. The stock is trending upward with positive news sentiment. It is expensive by traditional metrics but growth expectations justify the premium for medium-term holders."
  },
  "news_headlines": [
    { "title": "Tesla beats delivery estimates", "publisher": "Reuters", "published": "2025-04-30" }
  ]
}
```

---

## UI Layout

### Header
- App name: **Portfolio Intelligence** (small, top-left)
- Tagline: *"AI-powered investment analysis. No finance degree required."*
- Subtle gradient accent line under the header

---

### Search Section (center of page, hero-style)

**Search Input:**
- Large input field (full width, max-w-2xl centered)
- Placeholder: `Search company — e.g. Tesla, Apple, SAP`
- Icon: magnifying glass on the left
- Calls `GET /suggest?q={input}` on every keystroke (debounced 300ms)
- Shows dropdown with up to 5 autocomplete suggestions
- Each suggestion row: `[Company Name]  [TICKER]  [Exchange]`
- Clicking a suggestion fills the input and triggers analysis

**Analyze Button:**
- Right of input or below on mobile
- Label: `Analyze`
- Loading state: spinner + `Analyzing...`
- Disabled while loading

---

### Results Section (appears after analysis completes)

Show all sections with smooth fade-in animation.

---

#### 1. Company Header Card
- Company name (large, bold)
- Ticker badge + Exchange badge
- Sector › Industry › Country (muted text)
- Current price (prominent)
- Market cap

---

#### 2. Decision Banner (most prominent element)
A large banner card at the top of results:

```
┌─────────────────────────────────────────────────┐
│  FINAL DECISION          Confidence             │
│                                                  │
│    [ BUY ]               ████████░░  72%        │
│                                                  │
│  Primary reason: "Strong uptrend with..."       │
│  Horizon: Medium-term (3–6 months)              │
└─────────────────────────────────────────────────┘
```

Color coding (background tint):
- BUY  → green tint (emerald-900/50)
- HOLD → yellow tint (amber-900/50)
- SELL → red tint (rose-900/50)

Show confidence as both a percentage and a progress bar.

---

#### 3. Market Snapshot Grid
2-column grid (mobile: 1-column) of metric cards:

| Label | Value |
|---|---|
| Current Price | $ 245.50 |
| Market Cap | $782.10B |
| P/E Ratio | 62.30 |
| Forward P/E | 50.10 |
| Beta | 2.31 |
| Dividend | None |
| 1M Return | +8.40% ← green if positive, red if negative |
| 3M Return | +12.10% |
| Volatility | 52.10% |
| 52W High | $480.14 |
| 52W Low | $138.80 |

---

#### 4. Analysis Row
Three cards side by side (mobile: stacked):

**Trend Card**
- Large label: "Uptrend" with arrow icon ↑
- Subtitle: "Moderate strength"
- Color: green for uptrend, red for downtrend, grey for sideways

**Valuation Card**
- Label: "Overvalued" / "Fairly Valued" / "Undervalued"
- Color: red / green / blue

**Risk Card**
- Label: "High Risk"
- Score: 7.2 / 10 shown as arc gauge or progress bar
- Color: red > 7, amber > 4, green ≤ 4

---

#### 5. Sentiment Section

**Sentiment Banner:**
- Label: "Bullish" with emoji 🟢 / 🔴 / ⚪
- Market psychology badge: "Optimism"
- Score bar: -1.0 to +1.0 visualised

**Key Drivers** (if present):
- Bullet list of drivers

**Bull vs Bear Debate:**
Two side-by-side cards:
```
┌──────────────┐  ┌──────────────┐
│  🟢 BULL     │  │  🔴 BEAR     │
│  CASE        │  │  CASE        │
│              │  │              │
│  Headline    │  │  Headline    │
│  • arg 1     │  │  • arg 1     │
│  • arg 2     │  │  • arg 2     │
│  • arg 3     │  │  • arg 3     │
└──────────────┘  └──────────────┘
```

---

#### 6. Full Decision Reasoning

Expandable card (open by default):
- Primary reason (bold)
- Supporting reasons as bullet points
- ⚠ Biggest risk (amber/warning style)
- 📈 Price target note (if available)
- TL;DR box (slightly highlighted background): the `summary_for_layperson` text

---

#### 7. Recent News
Compact list (max 4 headlines):
- Publisher name (muted, small)
- Headline text
- Published date

---

#### 8. Patterns & Signals
If `analysis.patterns` is non-empty, show as info-style pill badges.

---

### Footer
- Muted text: `Data via yfinance · AI analysis · Not financial advice`
- Analysis time: `Completed in 4.2s`

---

## Error States

**Company not found:**
```
✗ Could not find "Xyz Corp"

Did you mean:
  • Tesla, Inc. (TSLA)
  • Tesco PLC (TSCO)
```

**Private company:**
```
ℹ SpaceX is a private company and is not publicly traded.
```

**API error:**
```
⚠ Analysis failed. Make sure the backend is running on localhost:8000
```

---

## UX Details

- Debounce autocomplete at 300ms
- Show loading skeleton cards while analysis runs (it takes 3–8 seconds)
- Scroll to results automatically when they appear
- All monetary momentum values: green if positive, red if negative
- All cards: rounded-xl, subtle border, backdrop-blur on dark bg
- Font: Inter or system-ui
- Transition: fade-in + slight slide-up on results
- Mobile first — stack everything vertically on small screens

---

## Complete API Integration Code

```typescript
// hooks/useAnalysis.ts

const API_BASE = "http://localhost:8000";

export async function fetchSuggestions(query: string) {
  if (query.length < 1) return [];
  const res = await fetch(`${API_BASE}/suggest?q=${encodeURIComponent(query)}`);
  const data = await res.json();
  return data.suggestions ?? [];
}

export async function analyzeCompany(query: string) {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}
```

---

## Component Tree (suggested)

```
App
├── Header
├── SearchSection
│   ├── SearchInput (with debounced autocomplete)
│   ├── SuggestionDropdown
│   └── AnalyzeButton
└── ResultsSection (conditional)
    ├── CompanyHeader
    ├── DecisionBanner          ← most prominent
    ├── SnapshotGrid
    ├── AnalysisRow (Trend / Valuation / Risk)
    ├── SentimentSection
    │   ├── SentimentBanner
    │   ├── BullBearDebate
    │   └── KeyDrivers
    ├── DecisionReasoning
    ├── NewsHeadlines
    └── PatternsAndSignals
```

---

Build this as a polished, production-quality UI. Dark theme. Clean spacing. No clutter.
The user should feel like they are using a professional investment tool, not a demo.
