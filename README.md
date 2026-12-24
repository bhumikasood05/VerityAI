# VerityAI — Evidence-First AI Competitor Intelligence Platform

> **Don't just trust AI. Verify the evidence.**

VerityAI is an open-source, end-to-end AI competitor intelligence platform focused on **Email Marketing Software** (with Mailchimp, Brevo, and MailerLite as initial example competitors — freely customizable with zero hardcoded pricing or feature data).

Unlike ordinary AI research assistants that generate summaries and attach links, VerityAI:
- Validates and requires **user confirmation of official competitor websites** before research begins.
- Collects live web pages respectfully (honoring `robots.txt`, rate limits, and refusing to bypass auth, paywalls, or CAPTCHAs).
- Archives immutable **HTML and text snapshots** on disk with **SHA-256 content hashes** and SQLite references.
- Extracts **atomic, single-fact claims** with structured context (plan tier, country, currency, billing cycle, contact/sending tier).
- Verifies that **every quoted passage actually exists** inside the saved snapshot (`EXACT` or `NORMALIZED` match with character offset).
- Evaluates claims across **four separate verification fields**:
  1. **Verdict:** `SUPPORTED` | `CONTRADICTED` | `CONFLICTING` | `INSUFFICIENT`
  2. **Source Type:** `OFFICIAL` | `THIRD_PARTY` | `BOTH` | `NONE`
  3. **Supporting Independent Sources** (deduplicated count)
  4. **Contradicting Independent Sources** (deduplicated count)
- Detects duplicated/dependent sources via content hash, canonical URL, 5-gram shingle Jaccard similarity, and shared publisher ownership groups.
- Guards marketing superlatives (e.g., *"the fastest"*) so official self-published pages alone cannot establish objective superiority.
- Distinguishes **outdated source discrepancies** from genuine current contradictions using publication/update dates.
- Ships with an interactive **Evaluation Harness** benchmarking verdict accuracy, quote verification, source deduplication, and freshness disambiguation.

## Architecture

- **Backend:** Python 3.11, FastAPI, SQLAlchemy, SQLite, HTTPX, BeautifulSoup4 (`lxml`), Pytest
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons
- **Optional Integrations (`.env`):** `TAVILY_API_KEY`, `SERPER_API_KEY`, `OPENAI_API_KEY` (works cleanly out of the box with DuckDuckGo HTML search and deterministic NLP verification fallback)

## Quick Start

### 1. Backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs available at `http://127.0.0.1:8000/docs`.

### 2. Frontend
```powershell
cd frontend
npm.cmd run dev
```
Open `http://localhost:5173`.

### 3. Tests & Evaluation
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Or run the evaluation benchmark directly from the **Evaluation Harness** tab in the UI (or `POST /api/evaluation/run`).

## Project Structure

```
VerityAI/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint
│   │   ├── config.py                # Pydantic settings
│   │   ├── database.py              # SQLite + SQLAlchemy engine
│   │   ├── models.py                # ORM models
│   │   ├── schemas.py               # Pydantic request/response schemas
│   │   ├── services/
│   │   │   ├── url_validator.py     # URL validation, suggestions & robots.txt check
│   │   │   ├── research_engine.py   # Web search + respectful page fetcher
│   │   │   ├── snapshot_store.py    # Immutable HTML/text snapshots + SHA-256 + date extraction
│   │   │   ├── source_dedup.py      # Dependency & publisher ownership clustering
│   │   │   ├── claim_extractor.py   # Atomic claim extraction (LLM optional + deterministic)
│   │   │   ├── evidence_matcher.py  # Passage retrieval & strict quote verification
│   │   │   ├── verification_engine.py # 4-field VerityAI verdict & freshness logic
│   │   │   └── pipeline.py          # End-to-end research orchestrator
│   │   ├── evaluation/
│   │   │   ├── benchmark_dataset.json
│   │   │   └── evaluator.py
│   │   └── routers/                 # competitors, runs, claims, sources, evaluation
│   ├── tests/
│   ├── snapshots/
│   ├── data/
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    └── src/
        ├── App.tsx
        ├── api.ts
        ├── types.ts
        ├── components/
        └── pages/
```

## License

MIT
