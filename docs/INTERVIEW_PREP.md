# Interview Prep

Anticipated questions and prepared answers, grounded in the actual code (file paths included so you can pull up the exact lines if asked to walk through it).

---

**Q: Walk me through what happens end-to-end when someone answers a free-text question wrong.**

`POST /api/lessons/{concept_id}/generate` (backend/app/routers/lessons.py) returns a question generated (or cache-served) by `lesson_service.generate_lesson_question`, grounded in that concept's knowledge-base doc, with the grading rubric kept server-side only. The learner submits an answer to `POST /api/attempts` (backend/app/routers/attempts.py): `grading_service.grade_free_text` scores it against the rubric via the LLM (or a keyword-overlap fallback), `srs.quality_from_answer` converts that score to a 0–5 quality rating, `srs.update_mastery` runs the deterministic SM-2 update, and — because the score was low — `rag_service.explain_why` embeds the question+answer, does a pgvector cosine search over that concept's chunks, and asks the LLM to compose a cited explanation from only those chunks. XP and streak update in the same request. All of that comes back as one `AttemptResponse`.

---

**Q: Why did you pick FastAPI over something like Next.js API routes or Flask?**

Python is the language the actual AI-engineering work (the LLM client, the RAG pipeline, the local embedding model) needed to be in regardless, so a Python backend avoided a language boundary between "the AI code" and "the API code." FastAPI specifically gives Pydantic-based request/response validation for free, which I reused for LLM structured-output validation — the same `BaseModel` classes validate both HTTP payloads and LLM JSON output.

---

**Q: How does your spaced-repetition/mastery algorithm actually work? Is it real or just a progress bar?**

It's a simplified SM-2 (`backend/app/services/srs.py`), the same family of algorithm Anki uses. Each (user, concept) tracks `repetitions`, `ease_factor`, and `interval_days`. A quality rating 0–5 (derived from MCQ correctness or an AI-graded free-text score) drives the update: below 3 resets repetitions to 0 and interval to 1 day; at or above 3, interval grows 1 → 6 → `interval × ease_factor` days, and ease_factor itself adjusts based on how close to a "5" the answer was. `get_next_activity` always serves an overdue review before a new concept, and gates new concepts behind their prerequisites all being `mastered`. It's covered by 10 unit tests that need no database — `tests/test_srs.py`.

---

**Q: What happens if the LLM returns malformed JSON, or all your models are down?**

Every LLM call (`services/llm_client.py::chat_completion_structured`) validates the response against a Pydantic schema. On a parse failure, it retries the *same* model once with a "that was invalid, fix it" message before giving up on that model. On a rate-limit/timeout/5xx, it doesn't retry that model at all — it moves straight to the next one in the `MODEL_PRIMARY`/`MODEL_FALLBACKS` chain. If every model fails, every call site (lesson generation, grading, RAG explanation) catches `LLMAllModelsFailedError` and degrades to a non-LLM fallback — a templated question, a keyword-overlap grading heuristic, or the raw retrieved excerpt — so a learner never sees a raw error just because a free-tier model happened to be rate-limited. I tested this path directly: the whole demo currently runs fine with `OPENROUTER_API_KEY` unset, which forces every call through its fallback.

---

**Q: Why pgvector instead of a real vector database like Pinecone or Qdrant?**

The knowledge base is ~23 documents / ~90 chunks. A dedicated vector database is solving a scale problem this project doesn't have — it would add a second account, a second network hop, and a second thing to keep consistent with the primary database, for zero benefit at this size. `pgvector` is a Postgres extension: same DB, same transaction, normal SQL with a `<=>` cosine-distance operator. I'd revisit that decision if the corpus were in the tens of thousands of chunks or needed approximate-nearest-neighbor indexing for latency — brute-force cosine search over 100 rows doesn't.

---

**Q: Why a local embedding model instead of an API?**

OpenRouter, which I use for the chat/completions calls, doesn't offer a clean embeddings endpoint across its free tier. Adding a second provider/API key just for embeddings was an unnecessary dependency for a 3-day build. `fastembed` runs a small ONNX model in-process with no PyTorch dependency (important on a small free-tier host), computes all 92 knowledge-base chunk embeddings once at seed time, and computes one small query embedding per wrong answer at request time — effectively free and with no rate limits.

---

**Q: This started as a React app — why did you rebuild the frontend in Streamlit, and what did that cost you?**

Partway through the build I switched frontend frameworks. The backend needed zero changes, because it was already a plain REST API with no assumptions about its caller — that's the main engineering point worth making here: decoupling the AI/backend logic from the presentation layer meant the pivot was cheap. What it cost: Streamlit reruns the whole script on every interaction rather than using client-side state/animation, so the polished Framer Motion gamification (XP fly-ins, pulsing "due" rings) became coarser primitives (`st.balloons()`, `st.metric()` deltas). PostHog capture also moved from client-side (`posthog-js`) to server-side (the `posthog` Python SDK, keyed by user UUID) — which is arguably *more* reliable, just structurally different. The original React build is still sitting in `archive_react_frontend/`, fully working, if you want to see the alternative.

---

**Q: How would you scale this?**

The two things that wouldn't scale as-is: (1) brute-force pgvector search — past a few thousand chunks I'd add an IVFFlat/HNSW index; (2) the synchronous FastAPI + synchronous OpenRouter client, which works fine in a threadpool at prototype traffic but would want an async LLM client and connection pooling under real concurrent load. The SRS engine, the DB schema, and the caching layer are already designed to scale linearly with users/concepts without changes — mastery lookups are indexed by `(user_id, concept_id)`, and the lesson cache means popular (concept, difficulty) pairs don't regenerate per-request.

---

**Q: What would you build next with more time?**

In priority order: (1) a real leaderboard beyond the current simple all-time/weekly XP ranking — leagues, promotion/demotion, like Duolingo's actual system; (2) a proper `xp_ledger`-backed history endpoint so the profile's XP chart is real data instead of an interpolated curve; (3) an evaluation harness that runs a fixed set of concepts through the LLM pipeline nightly and flags when generated-question quality degrades (an "LLM-as-judge" pass grading the grader); (4) swap the JWT-only auth for refresh tokens + session revocation; (5) redeploy behind Neon + Render + Streamlit Community Cloud (deliberately deferred for this submission).

---

**Q: What's the one thing in this codebase you're proudest of / would want a reviewer to look at first?**

`backend/app/services/srs.py` — it's the one differentiator that's provably *not* just an LLM prompt: a small, deterministic, fully unit-tested algorithm that happens to take a single scalar measurement from an LLM as its only external input. It's the clearest evidence of "I understand how to build an AI feature that's grounded in real software engineering, not just API calls to a model."
