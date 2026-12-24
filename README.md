# VerityAI — Evidence-First AI Competitor Intelligence Platform

> **Don't just trust AI. Verify the evidence.**

**Live Production App:** https://verityai-three.vercel.app  
**GitHub Repository:** https://github.com/bhumikasood05/VerityAI

VerityAI is an open-source, end-to-end AI competitor intelligence platform focused on **Email Marketing Software** (with Mailchimp, Brevo, and MailerLite as initial example competitors — freely customizable with zero hardcoded pricing or feature data).

Unlike ordinary AI research assistants that generate summaries and attach links, VerityAI:
- Validates and requires **user confirmation of official competitor websites** before research begins.
- Enforces **SSRF protection** (`ipaddress` validation blocking private, loopback, link-local including `169.254.169.254`, reserved, multicast, and unspecified IPv4/IPv6 addresses, DNS resolution checks, and redirect hop re-validation).
- Collects live web pages respectfully (honoring `robots.txt`, rate limits, and refusing to bypass auth, paywalls, or CAPTCHAs).
- Archives immutable **HTML and text snapshots** directly in **PostgreSQL** (with local disk copies in development) alongside **SHA-256 content hashes**.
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
- Ships with an **8-case deterministic invariant regression suite** comparing VerityAI against a naive unverified baseline.

## Production Status & Honest Capabilities

- **Live Mode:** The production deployment runs with **`llm_enabled: false`** (deterministic rule-based claim extraction & verification fallback) and **`search_api: duckduckgo_html`** (no paid API keys required). You can optionally configure `TAVILY_API_KEY`, `SERPER_API_KEY`, and `OPENAI_API_KEY` in environment variables.
- **Demo Data vs. Live Research:** The one-click **Launch 3-Min Judge Demo** seeds clearly labeled **synthetic fixtures** (`ApexMail`, `PulseSend`, `RelayBox`) executed through the real snapshotting, deduplication, quote-verification, and verdict pipeline. It displays an explicit **Demonstration Data** banner and is never presented as live competitor pricing.
- **Evaluation Limitations:** The built-in 8-case suite is a **deterministic invariant regression suite** verifying quote rejection, ownership deduplication, superlative guards, and stale-vs-contradiction handling. It is **not** a large-scale independent real-world benchmark.

## Architecture

```text
Browser → https://verityai-three.vercel.app
   ├── /*       → Static React + TypeScript + Vite SPA (frontend/dist)
   └── /api/*   → Python Serverless Function (api/index.py → backend/app/main.py)
                      └── Neon PostgreSQL (runs, claims, evidence, evals, durable snapshots)
```

- **Backend:** Python 3.11, FastAPI, SQLAlchemy (`NullPool` on Vercel serverless; SQLite locally), PostgreSQL (`psycopg2-binary`), HTTPX, BeautifulSoup4 (`lxml`), Pytest
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons

## Quick Start (Local Development)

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

### 3. Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## License

MIT
