"""
config.py — Central configuration for all agents and providers.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# LLM PROVIDER KEYS
# ─────────────────────────────────────────────
OPENAI_API_KEY   = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY   = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# ─────────────────────────────────────────────
# AGENT → LLM ROUTING
# ─────────────────────────────────────────────
# Each agent declares which provider it prefers.
# Options: "openai" | "gemini" | "claude" | "none"

AGENT_LLM_MAP = {
    "analysis":  "gemini",   # free tier, good at structured reasoning
    "sentiment": "claude",   # best at nuanced tone + debate generation
    "decision":  "claude",   # needs strong reasoning for final verdict
}

# ─────────────────────────────────────────────
# MODEL NAMES
# ─────────────────────────────────────────────
OPENAI_MODEL   = "gpt-4o-mini"
GEMINI_MODEL   = "gemini-1.5-flash"          # free tier model
CLAUDE_MODEL   = "claude-sonnet-4-20250514"  # fastest Sonnet

# ─────────────────────────────────────────────
# NEWS
# ─────────────────────────────────────────────
NEWS_ARTICLE_COUNT = 8

# ─────────────────────────────────────────────
# DEBUG
# ─────────────────────────────────────────────
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
