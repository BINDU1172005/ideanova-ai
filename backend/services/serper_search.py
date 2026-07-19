"""
Thin client for Serper.dev — returns real Google search results as
structured JSON. Used by the novelty agent so prior-art claims are
grounded in actual live web results instead of the model's training
knowledge, without needing a paid/billing-gated provider tool.

Free tier: 2,500 queries, no credit card at signup (as of mid-2026).
Get a key at https://serper.dev.
"""

import os
import requests

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
SERPER_URL = "https://google.serper.dev/search"
REQUEST_TIMEOUT = 20


class SearchError(RuntimeError):
    pass


def search_web(query: str, num_results: int = 6) -> list[dict]:
    """
    Returns a list of {title, link, snippet} dicts from a real Google
    search via Serper. Raises SearchError on any failure so callers only
    need to catch one exception type.
    """
    if not SERPER_API_KEY:
        raise SearchError("SERPER_API_KEY is not set in the environment (.env file).")

    try:
        resp = requests.post(
            SERPER_URL,
            headers={
                "X-API-KEY": SERPER_API_KEY,
                "Content-Type": "application/json",
            },
            json={"q": query, "num": num_results},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as e:
        raise SearchError(f"Network error calling Serper: {e}")

    if resp.status_code != 200:
        raise SearchError(f"Serper API error {resp.status_code}: {resp.text[:300]}")

    data = resp.json()
    organic = data.get("organic", [])
    results = []
    for item in organic[:num_results]:
        results.append({
            "title": item.get("title", ""),
            "link": item.get("link", ""),
            "snippet": item.get("snippet", ""),
        })
    return results


def format_results_for_prompt(results: list[dict]) -> str:
    """Render search results as plain numbered text to embed in an LLM prompt."""
    if not results:
        return "(No search results were returned for this query.)"
    lines = []
    for i, r in enumerate(results, start=1):
        lines.append(f"{i}. {r['title']}\n   {r['snippet']}\n   Source: {r['link']}")
    return "\n".join(lines)
