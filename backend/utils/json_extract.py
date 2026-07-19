"""
Small helper to pull a JSON object out of raw LLM text output.

Why this exists: even when we explicitly ask the model for "JSON only",
it sometimes wraps the answer in ```json fences, or adds a stray sentence
before/after. Rather than trust the model 100%, we defensively strip fences
and grab the outermost {...} block before parsing. This is the same logic
that was validated in the single-file prototype, pulled out here so every
backend service can reuse it instead of re-implementing string parsing.
"""

import json


class LLMJsonError(ValueError):
    """Raised when the model's response can't be parsed as the expected JSON."""


def extract_json(text: str) -> dict:
    if not text or not text.strip():
        raise LLMJsonError("Model returned empty text — nothing to parse.")

    cleaned = text.strip()

    # Strip common markdown code-fence wrapping, if present.
    if cleaned.startswith("```"):
        # remove leading ```json or ``` line
        first_newline = cleaned.find("\n")
        if first_newline != -1:
            cleaned = cleaned[first_newline + 1:]
        if cleaned.rstrip().endswith("```"):
            cleaned = cleaned.rstrip()[:-3]

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise LLMJsonError(
            "No JSON object found in model response. Raw text started with: "
            + cleaned[:120]
        )

    candidate = cleaned[start:end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as e:
        raise LLMJsonError(f"Model response looked like JSON but failed to parse: {e}")
