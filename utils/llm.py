"""
utils/llm.py — Unified LLM wrapper.

Supports:
  - OpenAI  (gpt-4o-mini)
  - Gemini  (gemini-1.5-flash, free tier)
  - Claude  (claude-sonnet via Anthropic SDK)

Usage:
    from utils.llm import call_llm
    response = call_llm("gemini", system_prompt, user_prompt)
"""

import os
import json
import logging
from config import (
    OPENAI_API_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY,
    OPENAI_MODEL, GEMINI_MODEL, CLAUDE_MODEL, DEBUG
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────

def call_llm(provider: str, system_prompt: str, user_prompt: str) -> str:
    """
    Route to correct LLM provider and return text response.

    Args:
        provider: "openai" | "gemini" | "claude"
        system_prompt: Instructions / persona for the model
        user_prompt: Actual user content / data to process

    Returns:
        str: Model's text response
    """
    if DEBUG:
        logger.debug(f"[LLM] Provider={provider}")
        logger.debug(f"[LLM] System={system_prompt[:120]}...")

    provider = provider.lower().strip()

    if provider == "openai":
        return _call_openai(system_prompt, user_prompt)
    elif provider == "gemini":
        return _call_gemini(system_prompt, user_prompt)
    elif provider == "claude":
        return _call_claude(system_prompt, user_prompt)
    else:
        raise ValueError(f"Unknown LLM provider: '{provider}'. Use openai | gemini | claude")


# ─────────────────────────────────────────────
# OPENAI
# ─────────────────────────────────────────────

def _call_openai(system_prompt: str, user_prompt: str) -> str:
    """
    Calls OpenAI Chat Completions API.

    Free tier: limited. Best model: gpt-4o-mini (cheap).
    Get key: https://platform.openai.com/api-keys
    Set: OPENAI_API_KEY=sk-...
    """
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
            temperature=0.3,
            max_tokens=1500,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"[OpenAI] Error: {e}")
        return _llm_error_response(str(e))


# ─────────────────────────────────────────────
# GEMINI
# ─────────────────────────────────────────────

def _call_gemini(system_prompt: str, user_prompt: str) -> str:
    """
    Calls Google Gemini API (free tier available).

    Free tier: 15 req/min, 1M tokens/day (gemini-1.5-flash).
    Get key: https://aistudio.google.com/app/apikey
    Set: GEMINI_API_KEY=AIza...
    """
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            system_instruction=system_prompt,
        )
        response = model.generate_content(
            user_prompt,
            generation_config={"temperature": 0.3, "max_output_tokens": 1500},
        )
        return response.text.strip()
    except Exception as e:
        logger.error(f"[Gemini] Error: {e}")
        return _llm_error_response(str(e))


# ─────────────────────────────────────────────
# CLAUDE (Anthropic)
# ─────────────────────────────────────────────

def _call_claude(system_prompt: str, user_prompt: str) -> str:
    """
    Calls Anthropic Claude API (claude-sonnet-4).

    Free tier: N/A — paid API, but very affordable.
    Get key: https://console.anthropic.com/
    Set: ANTHROPIC_API_KEY=sk-ant-...
    """
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1500,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return message.content[0].text.strip()
    except Exception as e:
        logger.error(f"[Claude] Error: {e}")
        return _llm_error_response(str(e))


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _llm_error_response(error: str) -> str:
    return json.dumps({
        "error": True,
        "message": f"LLM call failed: {error}",
        "fallback": "Unable to generate AI insight. Check API key and quota.",
    })


def parse_llm_json(text: str) -> dict:
    """
    Safely extract JSON from an LLM response that may contain markdown fences.
    """
    text = text.strip()
    # Strip ```json ... ``` fences
    if "```" in text:
        import re
        match = re.search(r"```(?:json)?\s*([\s\S]+?)```", text)
        if match:
            text = match.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        logger.warning(f"[LLM] Could not parse JSON: {text[:200]}")
        return {"raw": text}
