"""
Request/response shapes for the three agent endpoints. Kept as plain,
loosely-typed models (dicts pass through mostly untouched) because the
LLM's JSON output shape is trusted-but-verified at the utils.json_extract
layer, not re-validated field-by-field here — good enough for a student
project without adding a second layer of schema maintenance.
"""

from typing import Optional
from pydantic import BaseModel


class ScoutRequest(BaseModel):
    idea: str
    field: Optional[str] = ""


class EvolveRequest(BaseModel):
    idea: str
    prior_art_scan: dict


class DisclosureRequest(BaseModel):
    idea: str
    prior_art_scan: dict
    evolution: dict


class PdfRequest(BaseModel):
    idea: str
    disclosure_text: str
