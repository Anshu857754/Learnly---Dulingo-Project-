# Architecture

## System diagram

```
┌─────────────────────┐        HTTP/JSON (server-to-server)        ┌──────────────────────────┐
│   Streamlit app      │ ───────────────────────────────────────▶  │      FastAPI backend       │
│  streamlit_app/app.py│  ◀───────────────────────────────────────  │      backend/app/main.py   │
│  (Python, server-    │                                            │                            │
│   rendered UI)        │                                            │  routers/  → services/    │
└─────────────────────┘                                            │  models/   → SQLAlchemy    │
        │                                                            └──────────────────────────┘
        │ posthog-python (server-side capture)                                │        │
        ▼                                                                     ▼        ▼
┌─────────────────┐                                          ┌───────────────────┐  ┌─────────────────┐
│  PostHog Cloud   │                                          │  Postgres+pgvector │  │  OpenRouter      │
└─────────────────┘                                          │  (Neon in prod)    │  │  (LLM, chat API) │
                                                               └───────────────────┘  └─────────────────┘
                                                                        ▲
                                                                        │ embeddings computed locally
                                                                 ┌───────────────┐
                                                                 │  fastembed     │
                                                                 │  (in-process,  │
                                                                 │  no API call)  │
                                                                 └───────────────┘
```

Because Streamlit runs entirely server-side, the backend call is a normal server-to-server HTTP request — there's no browser involved, so no CORS configuration is needed on the FastAPI side for this frontend (the `CORS_ORIGINS` setting in `backend/app/config.py` is left in place as a no-op for this deployment, since it costs nothing to keep and would matter again if a browser-based client were added later).

---

## Backend (`backend/app/`)

```
main.py                  FastAPI app instance, CORS middleware, router registration
config.py                pydantic-settings: reads all env vars in one place
db.py                    SQLAlchemy engine/session/Base
models/                  ORM models (one file per table group)
schemas/                 Pydantic request/response models
routers/                 One file per resource: auth, skill_tree, next, lessons, attempts, profile, leaderboard
services/
  llm_client.py          OpenRouter wrapper: model fallback chain + structured-output validation/retry
  lesson_service.py      AI-generated lesson questions + DB-backed cache
  grading_service.py     MCQ exact-match grading; free-text AI grading + fallback heuristic
  srs.py                 The mastery/spaced-repetition engine (pure functions, no LLM, no I/O side effects beyond the DB)
  rag_service.py         pgvector retrieval + grounded explanation generation
  embeddings.py          Local embedding model wrapper (fastembed)
  xp_service.py          XP award formula + daily streak bookkeeping
core/
  security.py            JWT encode/decode, password hashing (argon2)
  deps.py                FastAPI dependency: get_current_user from a Bearer token
```

### Database schema

| Table | Purpose |
|---|---|
| `users` | account, XP total, streak counters |
| `units`, `concepts`, `concept_prerequisites` | the 6-unit / 23-concept skill tree and its prerequisite graph |
| `knowledge_documents`, `knowledge_chunks` | the curated markdown docs (one per concept) and their chunks, each chunk carrying a 384-dim `pgvector` embedding |
| `user_concept_mastery` | one row per (user, concept): SM-2 state (`repetitions`, `ease_factor`, `interval_days`), `mastery_score`, `status`, `next_review_at` |
| `lessons` | a cache of generated questions, keyed by `(concept_id, difficulty_level, question_type)`, reused up to 5 times before regenerating |
| `attempts` | full log of every answer: correctness/score, AI feedback, XP awarded, mastery before/after |
| `xp_ledger` | append-only XP transaction log (used to compute the "weekly" leaderboard) |

pgvector lives in the **same** Postgres instance as everything else rather than a separate vector database — see [`CONCEPTS_EXPLAINED.md`](CONCEPTS_EXPLAINED.md#why-pgvector-instead-of-a-dedicated-vector-database) for why.

### Request flow: answering a free-text question wrong (the full pipeline in one example)

1. Streamlit calls `POST /api/lessons/{concept_id}/generate` → `lesson_service.generate_lesson_question` checks the `lessons` cache; on a miss, it builds a prompt from the concept's knowledge-base doc and calls `llm_client.chat_completion_structured` against the `FreeTextPayload` schema (question + grading rubric + sample answer). The result (including the rubric — never sent to the client) is cached in `lessons`.
2. The client shows only `{question}` — no rubric, no answer key.
3. The learner submits an answer → `POST /api/attempts`.
4. `grading_service.grade_free_text` sends `{question, rubric, learner's answer}` to the LLM (schema: `GradingResult{score, feedback}`), or falls back to a keyword-overlap heuristic if every model in the chain fails.
5. `srs.quality_from_answer(score=...)` maps the 0–1 score to a 0–5 SM-2 "quality" rating.
6. `srs.update_mastery` — a pure, LLM-free function — updates `ease_factor`, `interval_days`, `repetitions`, `mastery_score`, and `status` (`locked → available → learning → review → mastered`), and computes `next_review_at`.
7. Since the score was low, `rag_service.explain_why` embeds the question+wrong-answer (via `fastembed`, no API call), does a pgvector cosine-similarity search over that concept's `knowledge_chunks`, and asks the LLM to compose a short explanation citing only the retrieved excerpts (or falls back to the raw top excerpt if generation fails).
8. `xp_service` awards XP proportional to the quality score and updates the daily streak.
9. The full `AttemptResponse` (score, feedback, new mastery state, XP, streak, grounded explanation + citations) goes back to Streamlit in one call.

### LLM client design (`services/llm_client.py`)

- Model IDs are never hardcoded — `MODEL_PRIMARY` and `MODEL_FALLBACKS` come from env, so switching providers/models is a config change.
- Every call requests JSON and validates it against a Pydantic schema; on a parse failure it retries the **same** model once with a "that wasn't valid JSON, fix it" repair prompt before giving up on it.
- On a hard failure (rate limit, timeout, 5xx) it does **not** retry that model — it moves straight to the next one in the chain, since retrying a model that's genuinely down just adds latency.
- If every model in the chain fails, it raises `LLMAllModelsFailedError`, and every call site (lesson generation, grading, RAG) catches it and degrades to a non-LLM fallback rather than surfacing a 500 to the learner.

### Deployment (planned, not yet done)

- **DB**: Neon (Postgres + pgvector, free tier)
- **Backend**: Render (free web service, plain Python buildpack, `uvicorn app.main:app`)
- **Frontend**: Streamlit Community Cloud (free, points at `streamlit_app/app.py`)
- Env vars needed on the backend: `DATABASE_URL, SECRET_KEY, ACCESS_TOKEN_EXPIRE_MINUTES, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, MODEL_PRIMARY, MODEL_FALLBACKS, EMBEDDING_MODEL_NAME, CORS_ORIGINS, ENVIRONMENT`
- Env vars needed on the frontend: `API_BASE_URL, POSTHOG_API_KEY, POSTHOG_HOST`

---

## Frontend (`streamlit_app/`)

```
app.py                   Entry point: auth gate, top nav, view dispatch via st.session_state["view"]
lib/
  api_client.py          requests-based wrapper mirroring the backend's REST contract
  analytics.py           PostHog Python SDK wrapper (server-side capture)
  session.py             st.session_state defaults + lesson-flow state helpers
views/
  landing.py             Sign up / log in
  nav.py                 Streak/XP header + Learn/Leaderboard/Profile tabs
  skill_tree.py           Unit/concept grid with the 5-state visual encoding + "Continue" (SRS-driven "what's next")
  lesson.py               The question loop: generate → answer → grade → feedback → RAG explanation → continue
  lesson_complete.py      End-of-lesson summary + balloons
  profile.py, leaderboard.py
```

Streamlit has no client-side routing or component state the way a SPA does — every interaction reruns the whole script top-to-bottom. The app models "what screen am I on" and "how far into this lesson am I" as plain values in `st.session_state`, which Streamlit persists across reruns for the same browser session. This is architecturally the same idea as the state machine a SPA would hold in React state/Zustand — it's just server-side instead of client-side.

See [`CONCEPTS_EXPLAINED.md`](CONCEPTS_EXPLAINED.md#why-streamlit-instead-of-react) for the tradeoffs of this choice versus the archived React version.
