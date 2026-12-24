<div align="center">

<img src="./docs/images/verityai-hero.svg" alt="VerityAI — Evidence-First AI Competitor Intelligence" width="100%" />

<br />

<p>
  <a href="https://verityai-three.vercel.app"><img src="https://img.shields.io/badge/Live_Demo-verityai--three.vercel.app-10B981?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo" /></a>
  <img src="https://img.shields.io/badge/Tests-49%2F49_Passing-059669?style=for-the-badge&logo=pytest&logoColor=white" alt="Tests" />
  <img src="https://img.shields.io/badge/Backend-FastAPI_%2B_Python_3.11-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Frontend-React_18_%2B_TypeScript-1C1917?style=for-the-badge&logo=react&logoColor=white" alt="React" />
  <img src="https://img.shields.io/badge/DB-Neon_PostgreSQL-0EA5E9?style=for-the-badge&logo=postgresql&logoColor=white" alt="Neon PostgreSQL" />
  <img src="https://img.shields.io/badge/License-MIT-78716C?style=for-the-badge" alt="MIT License" />
</p>

<p>
  <strong><a href="https://verityai-three.vercel.app">Try Live App</a></strong> ·
  <a href="#-architecture--pipeline">Architecture</a> ·
  <a href="#-live-product-preview">Screenshots</a> ·
  <a href="#-evaluation--honest-benchmarks">Evaluation</a> ·
  <a href="#-security--production-engineering">Security</a> ·
  <a href="#-local-quick-start">Quick Start</a>
</p>

</div>

---

## Why VerityAI Exists

> **Core Principle: A citation is not proof. Evidence must actually support the claim.**

Most AI research tools generate polished competitor comparisons, attach clickable URLs, and hope nobody checks the quotes. In real business research, that breaks down immediately:
- **Hallucinated quotes** appear next to real URLs.
- **Syndicated reprints & shared-owner review sites** (e.g., Capterra + GetApp under Gartner Digital Markets) inflate fake consensus.
- **Vendor marketing superlatives** (*"the fastest"*, *"#1"*) get repeated as objective fact.
- **Outdated blog posts** look identical to active contradictions.

**VerityAI** solves this by treating every competitor statement as an **auditable factual claim** backed by immutable **SHA-256 archived snapshots** in **Neon PostgreSQL**, literal quote verification, source dependency clustering, and temporal freshness disambiguation.

---

## Architecture & Pipeline

<p align="center">
  <img src="./docs/images/verityai-architecture.svg" alt="VerityAI End-to-End Verification Pipeline" width="100%" />
</p>

```text
Browser → https://verityai-three.vercel.app
   ├── /*       → Static React 18 + TypeScript + Vite SPA (frontend/dist)
   └── /api/*   → Python Serverless Function (api/index.py → backend/app/main.py)
                      └── Neon PostgreSQL (runs, claims, evidence, evals, durable snapshots)
```

### The Four-Field Verification Model
Instead of hiding uncertainty behind a single vague confidence score, VerityAI outputs **four separate, inspectable fields** for every claim:

| Field | Values | Why It Matters |
| :--- | :--- | :--- |
| **1. Verdict** | `SUPPORTED` · `CONTRADICTED` · `CONFLICTING` · `INSUFFICIENT` | Explicitly separates missing proof from genuine disagreement. |
| **2. Source Type** | `OFFICIAL` · `THIRD_PARTY` · `BOTH` · `NONE` | Guards vendor superlatives so self-published claims cannot self-verify. |
| **3. Supporting Ind. Sources** | Integer count (`+N`) | Deduplicated across identical hashes, canonical URLs, 5-gram overlap & parent owners. |
| **4. Contradicting Ind. Sources** | Integer count (`-M`) | Tracks independent counter-evidence separately instead of masking it. |

---

## Live Product Preview

<p align="center">
  <img src="./docs/images/verityai-live-eval.png" alt="VerityAI Live Production Evaluation Harness on Vercel" width="100%" />
</p>
<p align="center"><sub><i>Real production screenshot captured from <a href="https://verityai-three.vercel.app">https://verityai-three.vercel.app</a> showing the Evaluation Harness running against Neon PostgreSQL.</i></sub></p>

---

## Evaluation & Honest Benchmarks

<p align="center">
  <img src="./docs/images/verityai-benchmark.svg" alt="VerityAI vs Basic Unverified Workflow — 8-Case Deterministic Regression Suite" width="100%" />
</p>

> **Transparency Note:** The chart above reports results from our **8-case deterministic invariant regression suite** ([`benchmark_dataset.json`](./backend/app/evaluation/benchmark_dataset.json)) — **not** a large-scale real-world accuracy study. Every metric is computed live at `POST /api/evaluation/run` and persisted in PostgreSQL.

| Metric | Naive Unverified Baseline | VerityAI Engine | What It Verifies |
| :--- | :---: | :---: | :--- |
| Verdict Accuracy | `62.5%` | **`100%`** | Exact classification across all 4 verdict classes |
| Quote Verification Rate | `91.7%` (11/12) | **`100%`** (12/12) | Rejects fabricated quotes missing from the snapshot |
| Source Independence Accuracy | `62.5%` | **`100%`** | Clusters copied reprints & shared publisher owners |
| Freshness Disambiguation | `0%` | **`100%`** | Distinguishes stale 2022 posts from current conflicts |

---

## Security & Production Engineering

- **SSRF Defense ([`url_validator.py`](./backend/app/services/url_validator.py) & [`research_engine.py`](./backend/app/services/research_engine.py)):**
  - Validates IPv4, IPv6, and IPv4-mapped IPv6 addresses via Python's `ipaddress` module.
  - Blocks private, loopback, link-local (including `169.254.169.254` cloud metadata), reserved, multicast, and unspecified ranges.
  - Resolves DNS before fetching and rejects if **any** resolved IP is non-public.
  - Disables automatic HTTP redirects (`follow_redirects=False`) and re-validates every redirect hop (up to 5).
  - Verified by **40 automated SSRF regression tests** ([`test_ssrf.py`](./backend/tests/test_ssrf.py)).
- **Serverless Durability ([`database.py`](./backend/app/database.py) & [`models.py`](./backend/app/models.py)):**
  - Stores archived `snapshot_html` and `snapshot_text` directly inside **Neon PostgreSQL** alongside SHA-256 hashes — zero cross-instance `/tmp` data loss on Vercel.
  - Uses SQLAlchemy **`NullPool`** on Vercel serverless to avoid idle pooled connections against Neon's pooled endpoint (`-pooler`).
  - Preserves local SQLite seamlessly for zero-config development.
- **Respectful Crawling & Safe Rendering:** Honors `robots.txt`, stops on HTTP `401`/`403`/`429` or anti-bot challenges without bypassing, strips fetched HTML to plain text via BeautifulSoup, and renders quotes safely inside React JSX / `<pre>`.

---

## Production Status & Honest Limitations

- **Live Search & LLM Mode:** Production currently runs with **`llm_enabled: false`** (deterministic claim extraction & verification fallback) and **`search_api: duckduckgo_html`** (zero paid API keys required). Optional `TAVILY_API_KEY`, `SERPER_API_KEY`, and `OPENAI_API_KEY` are supported via environment variables.
- **Demo Data vs. Live Research:** The one-click **Launch 3-Min Judge Demo** runs clearly labeled synthetic fixtures (`ApexMail`, `PulseSend`, `RelayBox`) through the **real** SHA-256 snapshot, deduplication, quote-check, and verdict pipeline, displaying an explicit **Demonstration Data** banner. It is never presented as live competitor pricing.
- **Roadmap (v2):** Larger 100+ human-labeled real-world SaaS benchmark, NLI/LLM entailment scoring, per-IP rate limiting, and Alembic migrations for evolving schemas.

---

## Key API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service status, LLM flag, active search provider |
| `POST` | `/api/competitors/suggest` | Suggest & validate official websites for competitor names |
| `POST` | `/api/competitors/validate-url` | SSRF-aware URL validation & normalization |
| `POST` | `/api/runs` | Launch a live 3-competitor research run (requires confirmed URLs) |
| `POST` | `/api/runs/seed-olympiad-demo` | Seed archived synthetic benchmark run via full pipeline |
| `GET` | `/api/claims?run_id=...` | Filter atomic claims with full evidence & reasoning |
| `GET` | `/api/sources/{id}/snapshot` | Retrieve durable DB-backed snapshot text + SHA-256 hash |
| `POST` | `/api/evaluation/run` | Execute & persist the 8-case regression suite vs. baseline |

---

## Local Quick Start

```powershell
# 1. Backend (http://127.0.0.1:8000/docs)
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# 2. Frontend (http://localhost:5173)
cd frontend
npm.cmd run dev

# 3. Run full test suite (49 tests including SSRF regression tests)
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Repository Structure

```text
VerityAI/
├── api/index.py                  # Vercel Python ASGI entrypoint
├── vercel.json                   # Unified SPA + FastAPI serverless routing
├── requirements.txt              # Lean runtime dependencies for Vercel
├── docs/images/                  # README hero, architecture, benchmark & live screenshot
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, eager init
│   │   ├── config.py             # Pydantic env settings
│   │   ├── database.py           # SQLAlchemy (NullPool on Vercel / SQLite locally)
│   │   ├── models.py             # 6 ORM tables incl. durable snapshot_html/text
│   │   ├── routers/              # competitors, runs, claims, sources, evaluation
│   │   ├── services/             # url_validator (SSRF), research_engine, snapshot_store,
│   │   │                         # source_dedup, claim_extractor, evidence_matcher,
│   │   │                         # verification_engine, pipeline, olympiad_demo
│   │   └── evaluation/           # benchmark_dataset.json & fair baseline evaluator
│   ├── tests/                    # 49 pytest tests (verification, dedup, quote, SSRF)
│   └── Dockerfile                # Optional container deployment
├── frontend/                     # React 18 + TypeScript + Vite + Tailwind CSS
├── SUBMISSION.md                 # IRYS AI Olympiad (Challenge 02) submission pack
└── LICENSE                       # MIT License
```

<div align="center">
  <br />
  <p>Built by <a href="https://github.com/bhumikasood05">@bhumikasood05</a> · <strong>VerityAI:</strong> Don’t just trust AI. Verify the evidence.</p>
</div>
