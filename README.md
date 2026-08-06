# Learnly — a Duolingo-style AI Concepts Learner

An app that teaches AI/ML engineering concepts the Duolingo way: a skill tree of 23 concepts across 6 units, bite-sized lessons, XP, streaks — but with four things a static quiz app doesn't have:

1. **AI-generated adaptive lessons** — questions are written by an LLM per concept and difficulty, not pulled from a fixed question bank.
2. **AI-graded free-text answers** — "explain it in your own words" questions are scored and given feedback by an LLM, not just checked against an exact string.
3. **A real spaced-repetition mastery engine** — a deterministic (non-LLM) algorithm decides what you review next and when, based on a simplified version of the SM-2 algorithm.
4. **RAG-grounded explanations** — when you get something wrong, the "why" is retrieved from a curated knowledge base and cited, not freestyled by the model.

Analytics are wired up with PostHog end to end.

Built for the PW Central AI Team AI Engineer Intern assignment.

---

## Stack

- **Backend**: Python, FastAPI, SQLAlchemy, Postgres + pgvector, OpenRouter (LLM), fastembed (local embeddings)
- **Frontend**: Streamlit (Python, server-rendered)
- **Analytics**: PostHog (server-side capture via the Python SDK)

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full picture and [`docs/CONCEPTS_EXPLAINED.md`](docs/CONCEPTS_EXPLAINED.md) for a plain-English + technical explanation of every non-obvious decision in this repo.

> **Note on the frontend stack**: this project was first built with a React SPA (still present, untouched, at `archive_react_frontend/` — it's a fully working, build-verified app) and was then rebuilt on Streamlit. The backend needed zero changes for the switch — see [`docs/CONCEPTS_EXPLAINED.md`](docs/CONCEPTS_EXPLAINED.md#why-streamlit-instead-of-react) for why, and what was traded away.

---

## Repo layout

```
backend/            FastAPI app, SQLAlchemy models, Alembic migrations, seed scripts, knowledge base content, tests
streamlit_app/       Streamlit frontend (talks to the backend over plain HTTP/REST)
archive_react_frontend/   The original React (Vite+TS) frontend -- kept for reference, not wired up to run alongside streamlit_app
docs/                Everything described below
```

---

> **New to this repo, or setting it up on a different machine?** [`GETTING_STARTED.md`](GETTING_STARTED.md) is a no-assumptions, step-by-step walkthrough (install → run locally → deploy) written for someone doing this for the first time. The section below is the quick-reference version.

## Running it locally

### 1. Postgres with pgvector

You need a Postgres instance with the `pgvector` extension available. Options:

- **Docker** (fastest for local dev): `docker run -d --name learnly-pg -e POSTGRES_USER=learnly -e POSTGRES_PASSWORD=learnly -e POSTGRES_DB=learnly -p 5432:5432 pgvector/pgvector:pg16`
- **Neon** (free tier, recommended for the live/deployed database — pgvector is a one-click "enable extension" in their console)

### 2. Backend

```bash
cd backend
python -m venv .venv
./.venv/Scripts/activate        # Windows: .venv\Scripts\activate ; macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env            # fill in DATABASE_URL at minimum; OPENROUTER_API_KEY to enable real AI generation/grading

python -m alembic upgrade head
python -m scripts.seed_concepts
python -m scripts.seed_knowledge_base   # downloads a small local embedding model on first run
python -m scripts.seed_demo_user        # optional: demo@example.com / Demo1234!

uvicorn app.main:app --reload           # serves on http://localhost:8000
```

Run the test suite (fast, no DB/LLM required — these are the SRS algorithm unit tests):

```bash
pytest
```

### 3. Frontend (Streamlit)

```bash
cd streamlit_app
python -m venv .venv
./.venv/Scripts/activate
pip install -r requirements.txt

cp .env.example .env             # set API_BASE_URL=http://localhost:8000 ; optionally POSTHOG_API_KEY
streamlit run app.py             # serves on http://localhost:8501
```

Log in with the seeded demo account (`demo@example.com` / `Demo1234!`), or sign up fresh.

### Without an OpenRouter key

The app **still fully works** without `OPENROUTER_API_KEY` set — every LLM call site (lesson generation, free-text grading, RAG explanation wording) has a non-LLM fallback so the demo never breaks:

- Lesson generation falls back to one templated question per concept.
- Free-text grading falls back to a keyword-overlap heuristic against the rubric.
- RAG explanations fall back to the raw retrieved excerpt (still grounded, just not LLM-rewritten).

Add a real key + model names to see the actual AI-generated variety.

---

## What's genuinely tested

- `backend/tests/test_srs.py` — 10 unit tests covering the mastery/SRS algorithm's state transitions (no DB or network needed).
- The full user loop (register → skill tree → generate lesson → answer MCQ/free-text → RAG explanation on a wrong answer → XP/streak update → mastery unlocks the next concept → leaderboard/profile) was run end-to-end against a real Postgres+pgvector instance and a real embedding model, both via direct API calls and via a full browser session (Playwright) driving the actual Streamlit UI.

---

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — the technical architecture, request flow, DB schema
- [`docs/CONCEPTS_EXPLAINED.md`](docs/CONCEPTS_EXPLAINED.md) — every non-obvious decision explained twice: layman, then technical
- [`docs/INTERVIEW_PREP.md`](docs/INTERVIEW_PREP.md) — anticipated interview questions with prepared answers
- [`docs/PITCH_DECK.md`](docs/PITCH_DECK.md) — the 3–5 slide pitch content for the assignment submission
- [`docs/POSTHOG_SETUP.md`](docs/POSTHOG_SETUP.md) — the analytics event taxonomy and the dashboards to configure in the PostHog UI

## Deployment

Not yet done (deliberately deferred). The intended path: Neon (Postgres+pgvector) → Render (FastAPI backend) → Streamlit Community Cloud (frontend), all free-tier. See `docs/ARCHITECTURE.md` for the env vars each side needs.
