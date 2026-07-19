"""
IdeaForge backend — FastAPI app.

Why FastAPI instead of hitting the LLM straight from the browser (v1 of this
project): the API key can't live in client-side JS without being visible to
anyone who opens dev tools. Moving the three calls server-side means the key
stays in a .env file that never ships to the browser, and gives us a real
place to add validation, logging, or swap providers later without touching
the frontend at all.

Why not split this into microservices / add a message queue: the workload
is a strictly sequential pipeline (scout -> evolve -> disclose -> pdf) with
low, bursty traffic from one client at a time. A single FastAPI process
handles that fine; queues and separate services would add operational
overhead this project doesn't need yet.

Run with:  uvicorn main:app --reload --port 8000
"""

from dotenv import load_dotenv
load_dotenv()  # must run before services import os.getenv() at module load time

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import io

from models.schemas import ScoutRequest, EvolveRequest, DisclosureRequest, PdfRequest
from services.search import scout_prior_art
from services.evolution import suggest_evolution
from services.patent import draft_disclosure, render_disclosure_pdf
from services.llm_provider import LLMError

app = FastAPI(title="IdeaForge API", version="1.0.0")

# Frontend is a static HTML file opened separately (or served by any static
# host), so CORS is wide open here. Tighten allow_origins to your deployed
# frontend URL before/if you actually deploy this publicly.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/scout")
def scout(req: ScoutRequest):
    """Stage 1 — novelty agent: live web search for prior art."""
    try:
        return scout_prior_art(req.idea, req.field)
    except LLMError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.post("/api/evolve")
def evolve(req: EvolveRequest):
    """Stage 2 — evolution agent: suggest novelty-raising modifications."""
    try:
        return suggest_evolution(req.idea, req.prior_art_scan)
    except LLMError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.post("/api/disclosure")
def disclosure(req: DisclosureRequest):
    """Stage 3 — documentation agent: draft the invention disclosure text."""
    try:
        text = draft_disclosure(req.idea, req.prior_art_scan, req.evolution)
        return {"disclosure": text}
    except LLMError as e:
        raise HTTPException(status_code=502, detail=str(e))


@app.post("/api/pdf")
def pdf(req: PdfRequest):
    """Render an already-generated disclosure to a downloadable PDF."""
    try:
        pdf_bytes = render_disclosure_pdf(req.disclosure_text, req.idea)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=invention_disclosure.pdf"},
    )
