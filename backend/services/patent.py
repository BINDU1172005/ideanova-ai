"""
Documentation agent: synthesizes the idea + prior-art scan + evolution
suggestions into a formal one-page invention disclosure, and can render
that disclosure to a downloadable PDF with ReportLab.
"""

import io
import json
from datetime import date

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.enums import TA_JUSTIFY

from services.llm_provider import generate, LLMError


SYSTEM_PROMPT = """You are a documentation agent. Write a formal one-page invention \
disclosure (roughly 180-250 words) in plain prose (not JSON, not markdown headers, \
just well-structured paragraphs) that synthesizes: the original idea, what prior art \
was found, how the idea differs, and the recommended enhancements that increase \
novelty. Structure it with these implicit sections separated by blank lines: \
(1) Title and one-line summary, (2) Background / problem, (3) Description of the \
invention including the recommended enhancements, (4) Novelty statement referencing \
the prior art gap. Write it as the final formal document text only, nothing else — \
no preamble, no "here is the disclosure"."""


def draft_disclosure(idea: str, prior_art_scan: dict, evolution: dict) -> str:
    user_message = (
        f"Idea: {idea}\n\n"
        f"Prior-art scan: {json.dumps(prior_art_scan)}\n\n"
        f"Evolution suggestions: {json.dumps(evolution)}\n\n"
        "Write the invention disclosure now."
    )
    try:
        return generate(SYSTEM_PROMPT, user_message, use_search=False)
    except LLMError as e:
        raise LLMError(str(e))


def render_disclosure_pdf(disclosure_text: str, idea: str) -> bytes:
    """
    Turn the disclosure text into a simple, clean one-page PDF.
    Paragraphs are split on blank lines (matches how the LLM is prompted
    to structure its output).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=2.2 * cm,
        bottomMargin=2.2 * cm,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        title="Invention Disclosure",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DisclosureTitle", parent=styles["Title"], fontSize=16, spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "Meta", parent=styles["Normal"], fontSize=9, textColor="#555555", spaceAfter=18,
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=11, leading=16,
        alignment=TA_JUSTIFY, spaceAfter=12,
    )

    story = [
        Paragraph("Invention Disclosure", title_style),
        Paragraph(
            f"Generated {date.today().isoformat()} &middot; IdeaForge prior-art &amp; "
            f"innovation agent &middot; subject idea: {_escape(idea[:120])}",
            meta_style,
        ),
        Spacer(1, 6),
    ]

    for para in disclosure_text.split("\n\n"):
        para = para.strip()
        if para:
            story.append(Paragraph(_escape(para), body_style))

    doc.build(story)
    return buffer.getvalue()


def _escape(text: str) -> str:
    # ReportLab's Paragraph uses a small XML-like markup, so raw &, <, >
    # from the model's output need escaping or the PDF build throws.
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
