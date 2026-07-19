# IdeaNova AI

AI agent that takes a product idea, checks it against real prior art on the web, scores its novelty, and drafts a formal invention disclosure — built for the IBM SkillsBuild x AICTE AI Automation internship (SDG 9: Industry, Innovation & Infrastructure).

## Features

- 🔍 **Live prior-art search** — checks a real search engine (Serper/Google) for similar existing products
- 📊 **Novelty scoring** — rates how original the idea is based on what's actually found
- 🔧 **Evolution suggestions** — proposes specific changes to increase novelty
- 📄 **Invention disclosure generator** — drafts a formal write-up, exportable as PDF
- 🔌 **Swappable LLM backend** — works with Groq, Claude, or Gemini via one config change

## Tech Stack

- **Backend:** FastAPI (Python)
- **Frontend:** HTML/CSS/JavaScript (no framework, no build step)
- **Search:** Serper.dev API
- **LLM:** Groq / Anthropic Claude / Google Gemini
- **PDF export:** ReportLab

## Project Structure

```
ideaforge/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── services/
│   │   ├── llm_provider.py
│   │   ├── serper_search.py
│   │   ├── search.py
│   │   ├── evolution.py
│   │   └── patent.py
│   ├── models/
│   │   └── schemas.py
│   └── utils/
│       └── json_extract.py
└── frontend/
    └── index.html
```

## Getting Started

### Prerequisites

- Python 3.10+
- A free [Serper.dev](https://serper.dev) API key
- A free LLM API key ([Groq](https://console.groq.com/keys) recommended, or Anthropic/Gemini)

### Installation

```bash
git clone https://github.com/BINDU1172005/ideanova-ai.git
cd ideanova-ai/backend
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your keys:

```
SERPER_API_KEY=your_serper_key
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key
```

### Running

```bash
uvicorn main:app --reload --port 8000
```

Backend health check: `http://127.0.0.1:8000/api/health` → `{"status": "ok"}`

Open `frontend/index.html` in a browser to use the app. It connects to `http://127.0.0.1:8000` by default.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/scout` | Runs novelty check + prior-art search |
| POST | `/api/evolve` | Suggests improvements to raise novelty |
| POST | `/api/disclosure` | Generates invention disclosure text |
| POST | `/api/pdf` | Exports disclosure as PDF |

## Switching LLM Providers

Set `LLM_PROVIDER` in `.env` to `groq`, `anthropic`, or `gemini`, and add the matching API key. No code changes needed.

## Architecture

The pipeline runs as three sequential agent stages, each with its own responsibility:

1. **Novelty Agent** — searches the web, scores novelty, lists prior art
2. **Evolution Agent** — suggests changes to differentiate the idea
3. **Documentation Agent** — drafts the invention disclosure

Search and reasoning are handled as separate calls, so novelty claims are grounded in real search results rather than the model's own memory.

## License

Built as part of an academic internship project.
