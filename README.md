# IdeaNova AI — Prior Art & Innovation Agent

A three-stage AI pipeline that takes a raw product idea and turns it into a
structured innovation assessment and a draft invention disclosure:

```
Idea
  │
  ▼
Novelty agent        — real live web search, scores novelty, lists prior art found
  │
  ▼
Evolution agent       — proposes specific modifications that raise novelty
  │
  ▼
Documentation agent   — drafts a formal invention disclosure, exportable as PDF
```

Each stage is a single, focused call with a clear input → output contract
(structured JSON in, structured JSON or text out) and each stage's output is
fed as context into the next. That handoff of state between independent,
purpose-built steps is what makes this "agentic" rather than just one big
prompt — there's no single call trying to search, reason about novelty,
*and* write formal prose all at once.

## Why this stack

| Layer     | Choice                        | Why |
|-----------|-------------------------------|-----|
| Frontend  | Single static HTML/CSS/JS file (`frontend/index.html`) | No build step, nothing to deploy, nothing to break under deadline pressure. It calls the backend over `fetch()` instead of holding an API key in browser JS. |
| Backend   | FastAPI (Python)               | Small, readable, one process. Keeps API keys server-side instead of exposed in browser JS. |
| Search    | Serper.dev                     | Real Google search results, free tier (2,500 queries), no credit card required. Used so the novelty agent's prior-art claims are grounded in genuinely live web results. |
| LLM       | Groq, Claude, or Gemini — swap via `.env` | `services/llm_provider.py` is the only place that knows which vendor is in use — every other file just calls `generate()`. Groq is the default because it's free with no billing setup at all. |
| PDF       | ReportLab                      | Straightforward Python PDF generation, no external service. |
| Database  | None                            | The app is stateless request/response — nothing needs to persist between runs. Adding SQLite here would be complexity with no job to do. |

**Why search and reasoning are two separate calls instead of one provider's built-in search tool:** as of mid-2026, both Gemini's search grounding and Anthropic's `web_search` tool require a billing-enabled account, even for their advertised "free" allowances — a genuinely free, no-card path doesn't exist through either vendor's native tool anymore. Serper's search API and Groq's LLM inference are both still free with no card required, so splitting the pipeline into "fetch real results → have the LLM reason strictly over those results" keeps live-search grounding without needing to add billing anywhere. `services/search.py` calls Serper first, formats the results as plain text, and passes them to whichever LLM is configured — the LLM is explicitly instructed to use only URLs it was given, never invent one.

**Why not Next.js / a separate frontend deploy for this submission:** the
extra frontend framework, build pipeline, and second live deployment add
real failure surface (`npm install`, env wiring, CORS, two hosts to keep
alive) without changing what the grader actually sees. The architecture is
already split cleanly (frontend / backend / services), so a Next.js
frontend can be swapped in later against the same API without touching any
backend code — that's a natural "future work" line for a resume or viva,
not something that needed to exist for this deadline.

**Why one FastAPI process instead of separate microservices:** the
pipeline is strictly sequential with low, single-user traffic — one process
handles that with no queueing or service-discovery needed.

## Folder structure

```
ideaforge/
├── backend/
│   ├── main.py                 # FastAPI app — 5 endpoints (health, scout, evolve, disclosure, pdf)
│   ├── requirements.txt
│   ├── .env.example
│   ├── services/
│   │   ├── llm_provider.py     # swappable Claude/Gemini/Groq client
│   │   ├── serper_search.py    # real Google search results via Serper.dev
│   │   ├── search.py           # Stage 1: novelty / prior-art agent
│   │   ├── evolution.py        # Stage 2: evolution agent
│   │   └── patent.py           # Stage 3: disclosure text + PDF rendering
│   ├── models/
│   │   └── schemas.py          # request/response shapes
│   └── utils/
│       └── json_extract.py     # robust JSON parsing from LLM output
└── frontend/
    └── index.html              # UI, calls the backend, no API keys in the browser
```

*(The repo folder itself is still named `ideaforge/` — only the product's display name changed to IdeaNova AI. Renaming the folder is optional and purely cosmetic if you want full consistency before zipping for submission.)*

## Running it locally

**1. Backend**

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env:
#   SERPER_API_KEY  -> free key, no card, from https://serper.dev
#   LLM_PROVIDER    -> "groq" (recommended, free, no card), "anthropic", or "gemini"
#   the matching *_API_KEY for whichever LLM_PROVIDER you chose
#     Groq keys (free, no card): https://console.groq.com/keys
uvicorn main:app --reload --port 8000
```

Check it's alive: open http://127.0.0.1:8000/api/health — should return `{"status": "ok"}`.

**2. Frontend**

Just double-click `frontend/index.html`, or serve it with any static
server. It talks to `http://127.0.0.1:8000` by default (see the
`API_BASE` constant near the top of the `<script>` block in `index.html`
if you need to change it).

## Swapping the LLM provider

Edit `backend/.env`:

```
LLM_PROVIDER=anthropic   # or: gemini, groq
ANTHROPIC_API_KEY=sk-ant-...
# or
GEMINI_API_KEY=AIza...
# or
GROQ_API_KEY=gsk_...
```

Nothing else needs to change — `llm_provider.py` handles all three APIs behind
the same `generate()` function.

## What was actually tested

No live network access was available while building this, so the LLM API
calls themselves (which need real internet + a real key) haven't been
exercised end-to-end by me — that's on you to do once, tonight, with your
key in `.env`. What *has* been verified directly:

- All backend Python files parse without syntax errors.
- `utils/json_extract.py` correctly pulls JSON out of markdown-fenced and
  preamble-wrapped LLM-style text (the two failure modes that actually
  happen in practice).
- `services/patent.py`'s PDF renderer produces a real, valid PDF file from
  sample disclosure text.
- The frontend's JavaScript has valid syntax and calls only the FastAPI
  backend — no direct calls to any LLM vendor from the browser.

**Before you submit:** run the backend, open the frontend, and click through
all four steps (scout → evolve → disclosure → PDF) once with your real API
key, to confirm the request/response shape your provider expects still
matches what's coded here (vendor API shapes do occasionally change).

## What I'd tell an interviewer

"I kept the architecture as three independent, single-responsibility
services behind one FastAPI process, because the workload is sequential
and low-traffic — a queue or microservices would add operational cost
without a job to do yet. Search and reasoning are also split into two
separate calls, so the prior-art claims are grounded in real search
results rather than the model's memory. Each service takes structured
input and returns structured output, so if the project grows, any one
stage — say, swapping the novelty search for a real patent-database API —
can be replaced without touching the others."
