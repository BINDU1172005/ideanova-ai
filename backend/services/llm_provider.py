"""
Thin, provider-agnostic wrapper around whichever LLM API we're using.

Design decision: we deliberately use raw `requests` calls to each provider's
REST endpoint instead of pulling in the anthropic-sdk / google-generativeai
packages. For a 3-endpoint student project this keeps the dependency list
small (one HTTP library instead of two heavy SDKs) and makes it obvious
exactly what request is being sent — useful if you get asked "walk me
through what happens when a request comes in" in a viva/interview.

Swap providers by changing LLM_PROVIDER in .env — nothing else in the
codebase needs to change, because every service module calls generate()
or generate_with_search() from here, not a specific vendor's API directly.
"""

import os
import requests

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic").lower()
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

REQUEST_TIMEOUT = 60  # seconds — web-search-backed calls can take a while


class LLMError(RuntimeError):
    """Raised for any provider/network/response error, so routes can catch one type."""


def generate(system: str, user_message: str, use_search: bool = False) -> str:
    """
    Send one turn to whichever provider is configured and return the
    concatenated text of the response. `use_search` turns on the
    provider's built-in web-search tool for the novelty/prior-art agent.
    """
    if LLM_PROVIDER == "gemini":
        return _call_gemini(system, user_message, use_search)
    elif LLM_PROVIDER == "anthropic":
        return _call_anthropic(system, user_message, use_search)
    elif LLM_PROVIDER == "groq":
        return _call_groq(system, user_message)
    else:
        raise LLMError(f"Unknown LLM_PROVIDER '{LLM_PROVIDER}' — use 'anthropic', 'gemini', or 'groq'.")


def _call_anthropic(system: str, user_message: str, use_search: bool) -> str:
    if not ANTHROPIC_API_KEY:
        raise LLMError("ANTHROPIC_API_KEY is not set in the environment (.env file).")

    body = {
        "model": ANTHROPIC_MODEL,
        "max_tokens": 4000,
        "system": system,
        "messages": [{"role": "user", "content": user_message}],
    }
    if use_search:
        body["tools"] = [{"type": "web_search_20250305", "name": "web_search"}]

    try:
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=body,
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as e:
        raise LLMError(f"Network error calling Anthropic API: {e}")

    if resp.status_code != 200:
        raise LLMError(f"Anthropic API error {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    if data.get("stop_reason") == "max_tokens":
        raise LLMError("Response was cut off (hit max_tokens). Try a shorter idea description.")

    text = "\n".join(
        block.get("text", "") for block in data.get("content", []) if block.get("type") == "text"
    ).strip()
    if not text:
        raise LLMError(f"Anthropic returned no text content (stop_reason={data.get('stop_reason')}).")
    return text


def _call_gemini(system: str, user_message: str, use_search: bool) -> str:
    if not GEMINI_API_KEY:
        raise LLMError("GEMINI_API_KEY is not set in the environment (.env file).")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user_message}]}],
    }
    if use_search:
        # Gemini's built-in Google Search grounding tool.
        body["tools"] = [{"google_search": {}}]

    try:
        resp = requests.post(url, json=body, timeout=REQUEST_TIMEOUT)
    except requests.RequestException as e:
        raise LLMError(f"Network error calling Gemini API: {e}")

    if resp.status_code != 200:
        raise LLMError(f"Gemini API error {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise LLMError("Gemini returned no candidates — check the prompt or API key.")

    parts = candidates[0].get("content", {}).get("parts", [])
    text = "\n".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise LLMError("Gemini returned an empty response.")
    return text


def _call_groq(system: str, user_message: str) -> str:
    """
    Groq's API is OpenAI-compatible (chat completions shape). No built-in
    search tool here — Groq is used purely for reasoning, with real search
    results already embedded in user_message by services/search.py.
    """
    if not GROQ_API_KEY:
        raise LLMError("GROQ_API_KEY is not set in the environment (.env file).")

    body = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_message},
        ],
        "max_tokens": 4000,
    }

    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },
            json=body,
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as e:
        raise LLMError(f"Network error calling Groq API: {e}")

    if resp.status_code != 200:
        raise LLMError(f"Groq API error {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    choices = data.get("choices", [])
    if not choices:
        raise LLMError("Groq returned no choices — check the model name and API key.")

    text = choices[0].get("message", {}).get("content", "").strip()
    if not text:
        raise LLMError("Groq returned an empty response.")
    return text
