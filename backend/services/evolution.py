"""
Evolution agent: given the original idea and the novelty agent's prior-art
scan, proposes 2-3 concrete modifications that would raise novelty relative
to what was actually found (not generic advice).
"""

import json

from services.llm_provider import generate, LLMError
from utils.json_extract import extract_json, LLMJsonError


SYSTEM_PROMPT = """You are an innovation-evolution agent. You will be given an idea \
and a real prior-art scan result (score, prior art found, differentiators). Propose \
2-3 concrete, specific modifications to the idea that would plausibly increase its \
novelty relative to the prior art actually listed. Each suggestion must reference or \
work around something specific from the prior art list, not be generic advice. \
Respond with ONLY a single JSON object, no markdown fences, no preamble:
{
  "suggestions": [ { "title": "<short name of the modification>", "rationale": "<1-2 sentences explaining how this specifically differentiates it from the listed prior art>", "projected_score": <integer 0-100, must be higher than the current score> } ]
}
Output the JSON object and nothing else."""


def suggest_evolution(idea: str, prior_art_scan: dict) -> dict:
    user_message = (
        f"Original idea: {idea}\n\n"
        f"Prior-art scan result (JSON): {json.dumps(prior_art_scan)}\n\n"
        "Propose 2-3 specific modifications and their projected novelty scores."
    )
    try:
        raw_text = generate(SYSTEM_PROMPT, user_message, use_search=False)
        return extract_json(raw_text)
    except (LLMError, LLMJsonError) as e:
        raise LLMError(str(e))
