# VerityAI — IRYS AI Olympiad (Challenge 02) Submission Pack

> **Deadline:** 1 January 2027, 11:59 PM IST  
> **Honesty Note:** Do not claim official IRYS integration or unbuilt features. Fill in the placeholder URLs (`<GITHUB_URL>`, `<DEMO_VIDEO_URL>`, `<LIVE_URL>`) once published.

---

## 1. Application / Tool Name
**VerityAI — Evidence-First AI Competitor Intelligence**

---

## 2. Product Sense (Problem & Solution)
**Problem:** Startup founders, entrepreneurs, and business analysts routinely ask AI assistants to compare SaaS competitors (starting with email marketing platforms like Mailchimp, Brevo, and MailerLite). Standard AI tools generate polished summaries with links attached — yet links are not proof. Quotes can be fabricated, copied press releases inflate consensus, marketing superlatives get repeated as fact, and outdated blog posts appear as active contradictions.

**Solution:** VerityAI treats every AI-extracted competitor statement as an auditable claim. Before issuing a verdict, it archives immutable HTML/text snapshots with SHA-256 hashes, verifies that every quoted passage literally exists in the saved snapshot, clusters dependent/copied/shared-owner sources, separates vendor superlatives from objective facts, and distinguishes stale evidence from genuine current contradictions.

---

## 3. What Did You Build On?
Select **Other** (independently built) and note the actual stack:
- **Backend:** Python 3.11, FastAPI, SQLAlchemy, PostgreSQL (Neon in production; SQLite for local dev), HTTPX, BeautifulSoup4 (`lxml`), Pytest
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons
- **Deployment:** Unified Vercel project (`frontend/dist` static SPA + `api/index.py` FastAPI serverless function + Neon PostgreSQL)
- **Research & Verification Mode:** Production currently runs with **`llm_enabled: false`** (deterministic claim extraction & verification fallback) and **`search_api: duckduckgo_html`** (no paid API keys required). Optional `TAVILY_API_KEY`, `SERPER_API_KEY`, and `OPENAI_API_KEY` can be enabled via environment variables.
- **Demo Data vs. Live Research:** The one-click **Launch 3-Min Judge Demo** uses clearly labeled synthetic fixtures (`ApexMail`, `PulseSend`, `RelayBox`) executed through the real snapshotting, deduplication, quote-verification, and verdict pipeline — it is never presented as live competitor pricing.
- *No official IRYS technology or integration is claimed.*

---

## 4. Public GitHub Repository
https://github.com/bhumikasood05/VerityAI

---

## 5. Demo Video (≤ 3 Minutes — YouTube / LinkedIn)
`<DEMO_VIDEO_URL>`

### Suggested 3-Minute Script
- **0:00 – 0:25 | The Hook (Problem)**  
  *"When founders ask AI to compare competitors, a citation isn't proof. AI can invent quotes, count syndicated reprints as five independent sources, and confuse a 2022 blog post with a current contradiction. That's why I built VerityAI."*
- **0:25 – 0:45 | Live Setup (`New Research`)**  
  Show the 3 competitor cards with **Suggest Official Websites** + explicit **Confirm Official Site** gate (no hardcoded prices). Click **Launch 3-Min Judge Demo** *(note clearly on screen that these are archived synthetic fixtures running through the real pipeline)*.
- **0:45 – 1:45 | The Core Innovation (`Matrix` → `Evidence Drawer`)**  
  Click three claims in order:
  1. **Free plan (`SUPPORTED` with stale note):** 2022 review flagged as outdated, not an active conflict.
  2. **Unlimited SMS (`INSUFFICIENT`):** Injected fabricated quote rejected because it doesn't exist in the saved snapshot.
  3. **Automated workflows (`+1` not `+2`):** Capterra + GetApp share parent ownership (Gartner Digital Markets), so they cluster into **1 independent source**.
- **1:45 – 2:10 | Traceability (`Snapshots` + `Export Brief`)**  
  Open a snapshot to show the immutable archived text and SHA-256 hash. Click **Export Brief (`.md`)** to download the structured report.
- **2:10 – 2:45 | Measurable Evaluation (`Evaluation`)**  
  Click **Run Regression Suite**. Show the measured delta on the **8-case deterministic regression suite** (not a large-scale real-world study):
  - Verdict Accuracy: `62.5%` (baseline) → `100%` (VerityAI)
  - Quote Verification Accuracy: `91.7%` (11/12; baseline accepted the fabricated quote) → `100%` (12/12)
  - Source Independence Accuracy: `62.5%` → `100%`
  - Freshness Disambiguation: `0%` → `100%`
  *(State transparently that these 8 cases verify core invariants and that a larger human-labeled real-world dataset is next on the roadmap.)*
- **2:45 – 3:00 | Close**  
  *"VerityAI: Don't just trust AI. Verify the evidence."*

---

## 6. Live Deployment
https://verityai-three.vercel.app

*(Single-domain unified Vercel deployment serving the React + Vite frontend and FastAPI Python serverless backend via `/api/*`, backed by Neon PostgreSQL with durable DB-stored snapshots.)*

---

## 7. Coolest Thing (Most Impressive Technical Feature)
**The 4-Field Evidence Verification & Anti-Hallucination Engine.** Instead of returning a single opaque confidence score, VerityAI archives every page with a SHA-256 hash, requires literal quote verification (`EXACT` / `NORMALIZED` substring match with character offset), clusters dependent sources via 5-gram shingle Jaccard similarity and a shared publisher ownership map, blocks vendor superlatives from being self-verified, and separately reports:
1. `verdict` (`SUPPORTED` | `CONTRADICTED` | `CONFLICTING` | `INSUFFICIENT`)
2. `source_type` (`OFFICIAL` | `THIRD_PARTY` | `BOTH` | `NONE`)
3. `supporting_independent_sources`
4. `contradicting_independent_sources`

---

## 8. Elevator Pitch
*"VerityAI is an evidence-first AI competitor intelligence platform that stops AI research tools from bluffing. It researches email marketing competitors, archives SHA-256 source snapshots, verifies that every quoted passage literally exists, deduplicates copied or shared-owner sources, and flags stale claims instead of turning them into false contradictions—so founders and analysts can verify the evidence before making a decision."*

---

## Pre-Submission Checklist
- [ ] Run `backend\.venv\Scripts\python.exe -m pytest -v` (9/9 passing)
- [ ] Run `frontend> npm.cmd run build` (0 errors)
- [ ] Push clean repo to public GitHub (confirm no `.env` or API keys committed)
- [ ] Deploy backend (Render/Railway) and frontend (Vercel) and test **Launch 3-Min Judge Demo** + **Evaluation** on the public URL
- [ ] Record & upload ≤ 3-minute demo video (public YouTube or LinkedIn link)
- [ ] Submit before **1 January 2027, 11:59 PM IST**
