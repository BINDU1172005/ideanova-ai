"""
Novelty agent: given an idea, gets REAL live web search results (via
Serper.dev, a genuinely free-tier Google search API with no billing
requirement), then hands those results to the configured LLM to score
novelty and extract prior art — strictly from what the search actually
returned.

Why split search and reasoning into two separate calls instead of using
an LLM provider's built-in search tool: as of mid-2026, Gemini's and
Anthropic's built-in search/grounding tools both require a billing-enabled
account even to use their "free" allowance, while Serper's search API and
Groq's LLM inference are both genuinely free with no card required. This
keeps the pipeline fully live-search-backed without needing to enable
billing anywhere.
"""

from services.serper_search import search_web, format_results_for_prompt, SearchError
from services.llm_provider import generate, LLMError
from utils.json_extract import extract_json, LLMJsonError


SYSTEM_PROMPT = """You are a prior-art research agent. You will be given an idea and \
a numbered list of REAL live web search results already gathered for it. Base every \
claim strictly on those search results — never invent a product, company, or source \
that isn't in the list, and never invent or guess a source_url; only use URLs that \
appear in the results given to you. Respond with ONLY a single JSON object, no \
markdown fences, no preamble, no explanation before or after it. Schema:
{
  "novelty_score": <integer 0-100>,
  "verdict": "<one or two plain-English sentences on how novel this is>",
  "prior_art": [ { "name": "<product/company>", "description": "<one sentence>", "source_url": "<url copied exactly from the search results>" } ],
  "differentiators": [ "<specific way the idea differs from what was found>" ]
}
If the search results contain nothing closely similar, prior_art can be an empty \
array and novelty_score should be high. Keep descriptions under 25 words each. \
Output the JSON object and nothing else."""


def scout_prior_art(idea: str, field: str = "") -> dict:
    search_query = f"{idea} {field}".strip()

    try:
        results = search_web(search_query, num_results=6)
    except SearchError as e:
        raise LLMError(f"Web search failed: {e}")

    results_text = format_results_for_prompt(results)

    user_message = (
        f"Idea: {idea}\n"
        f"Field/industry: {field or 'not specified'}\n\n"
        f"Live web search results for this idea:\n{results_text}\n\n"
        "Using ONLY the search results above, return the JSON result."
    )

    try:
        raw_text = generate(SYSTEM_PROMPT, user_message, use_search=False)
        parsed = extract_json(raw_text)
    except (LLMError, LLMJsonError) as e:
        raise LLMError(str(e))

    # Keep the raw search results around too — handy for debugging / a
    # viva question like "show me what the search actually returned".
    parsed["_raw_search_results"] = results
    return parsed
