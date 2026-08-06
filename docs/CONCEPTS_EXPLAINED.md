# Concepts Explained — Layman + Technical

Every non-obvious decision in this repo, explained twice: first in plain language, then precisely. Read this before an interview about this project — it's written so you can explain *why*, not just *what*.

---

## What this app actually is

**Layman**: It's a Duolingo clone for AI/ML concepts — a skill tree of topics, short lessons, XP and streaks. The twist is that the questions are written by an AI on the fly (so they're not the same five questions every time), free-text answers get graded by an AI instead of just checked against an exact string, a proper spaced-repetition algorithm decides what you should review and when, and wrong answers get explained using a citation-backed lookup instead of the AI just making something up.

**Technical**: A FastAPI backend exposes a REST API backed by Postgres (with the `pgvector` extension) and OpenRouter for LLM access. A Streamlit frontend consumes that API. Four subsystems compose to deliver the "AI-native" experience: an LLM-backed generation pipeline with structured-output validation and a model-fallback chain; an LLM-backed grading pipeline for free-text answers; a deterministic (non-LLM) spaced-repetition/mastery engine; and a RAG pipeline over a curated knowledge base for grounded wrong-answer explanations.

---

## Why FastAPI (and Python) for the backend

**Layman**: Python is the language most AI/ML tooling is built in, so using it for the backend signals "I can build the AI-engineering parts, not just call an API from any language." FastAPI specifically is a modern, fast way to build a JSON API in Python with very little boilerplate.

**Technical**: FastAPI gives request/response validation for free via Pydantic (which we reuse for LLM structured-output validation — the same `BaseModel` pattern that validates HTTP request bodies also validates LLM JSON output), automatic OpenAPI docs, and native async support (though this project deliberately uses synchronous endpoints — see below). It's also the de facto standard for shipping a Python-based AI service, which is the ecosystem this assignment is graded against.

### Why synchronous endpoints instead of `async def` everywhere

**Layman**: Making everything "async" is a common instinct for a Python web service, but it adds real complexity (async database drivers, async HTTP clients) for a benefit that only shows up under high concurrent load — which a 3-day prototype demo will never hit.

**Technical**: FastAPI runs plain `def` endpoints in a threadpool automatically, so I/O-bound calls (Postgres via `psycopg`, OpenRouter via the synchronous `openai` client) don't block the event loop even without `async def`. Given the DB layer (SQLAlchemy) and the LLM client are both synchronous, this avoids needing `asyncpg`/`AsyncSession`/`AsyncOpenAI` and the added debugging surface that comes with mixing sync and async code — a deliberate simplification, not an oversight.

---

## Auth: JWT + argon2

**Layman**: When you log in, the server gives you a signed token instead of a session cookie. Your browser (or in this case, Streamlit's server) sends that token back on every request to prove who you are. Passwords are never stored in plain text — they're run through a one-way scrambling function (argon2) so even if the database leaked, the actual passwords couldn't be recovered.

**Technical**: `POST /api/auth/login` returns a JWT (HS256, signed with `SECRET_KEY`, `sub` claim = user UUID, `exp` = now + `ACCESS_TOKEN_EXPIRE_MINUTES`). Every protected endpoint depends on `core.deps.get_current_user`, which decodes the Bearer token and loads the user row. Passwords are hashed with `argon2-cffi` (`argon2.PasswordHasher`), which is the current OWASP-recommended algorithm over bcrypt/PBKDF2 for new projects. No refresh-token flow was built — a deliberate scope cut for a 3-day prototype; tokens just expire after 24h and the user logs in again.

---

## What is RAG (Retrieval-Augmented Generation)?

**Layman**: Instead of asking an AI "why was this wrong?" and trusting whatever it says, we first look up the actual relevant paragraph from our own curated notes, hand that paragraph to the AI, and tell it "only use this, don't make anything up." The explanation you see is grounded in a real source you can check (the citation chip), not the model's unverified opinion.

**Technical**: On a wrong/low-scoring answer, `rag_service.explain_why` embeds `{question + wrong answer}` using a local embedding model, runs a cosine-similarity search (`ORDER BY embedding <=> query_vector` via `pgvector`) over that concept's `knowledge_chunks`, and passes the top-3 chunks to the LLM with an instruction to cite them as `[1]`, `[2]`, etc. and introduce no outside facts. The response includes the source document title and excerpt for each citation, which the UI renders as an expandable footnote. If the LLM call fails, the raw top-ranked chunk is shown verbatim (retrieval survives even if generation doesn't) — RAG never falls back to an ungrounded freestyle answer.

## Why pgvector instead of a dedicated vector database

**Layman**: There are specialized databases just for "find me the most similar text" (Pinecone, Weaviate, Qdrant). For a knowledge base this small (23 documents, ~90 chunks), spinning up a whole separate service for that one job is over-engineering — it's an extra account, an extra network hop, and an extra thing that can go down, for a workload a regular database extension handles fine.

**Technical**: `pgvector` is a Postgres extension that adds a `vector` column type and distance operators (`<=>` for cosine distance) directly usable in normal SQL/SQLAlchemy queries. At ~100 rows, brute-force cosine search is fast with no index needed. Using it keeps mastery-state writes and knowledge retrieval in the same transactional database rather than juggling consistency between two systems — a deliberately "boring" infra choice, which is itself a legitimate engineering signal: reaching for a dedicated vector DB by default, regardless of scale, is a common overreach this project avoids on purpose.

---

## Embeddings: what they are, and why a local model

**Layman**: An embedding turns a piece of text into a list of numbers such that "similar meaning" texts end up as nearby points in space. That's what makes "find the paragraph most relevant to this wrong answer" possible — it's comparing those number-lists, not the raw words.

**Technical**: Chunks are embedded once at seed time (`scripts/seed_knowledge_base.py`) using `fastembed` (`BAAI/bge-small-en-v1.5`, 384 dimensions), an ONNX-runtime library with no PyTorch dependency — important on a small free-tier host. OpenRouter (a chat-completions proxy) doesn't offer a clean embeddings endpoint across its free tier, and adding a second paid API just for embeddings would be an unnecessary dependency when a small local model does the job for zero marginal cost and no rate limits. Query-time embedding (the wrong answer + question, at request time) reuses the same lazily-loaded singleton model, so the only "cost" is one extra vector computed per wrong answer.

---

## Spaced repetition / the mastery engine (`services/srs.py`)

**Layman**: This is the actual "adaptive difficulty" part of a Duolingo-style app, and — importantly — it's **not** an AI feature. It's a plain, deterministic formula (a simplified version of the well-known "SM-2" algorithm used by flashcard apps like Anki) that decides, based on how well you've been doing on a concept, when you should see it again: get it right repeatedly and the gap between reviews grows (1 day → 6 days → ~15 days → ...); get it wrong and it resets to daily review. The AI only ever supplies one number into this — how good your answer was — the rest is ordinary code.

**Technical**: Each `user_concept_mastery` row tracks `repetitions`, `ease_factor` (starts at 2.5, floor 1.3), `interval_days`, and a `mastery_score` (an exponential moving average, not part of classic SM-2, added so "how well do you know this" can be shown as a single 0–1 number for skill-tree difficulty selection and UI progress rings). The bridge between the AI-graded free-text score and this deterministic algorithm is `quality_from_answer`: it maps an MCQ correctness flag or a 0–1 AI score to a 0–5 SM-2 "quality" rating — the *only* place an LLM output touches this system, and only as a single scalar. `get_next_activity` picks the earliest due review (`next_review_at <= now`) before ever serving a new concept, and only serves new concepts whose prerequisites are all `mastered` — see `concept_prerequisites`. This whole module is pure functions with no I/O beyond ORM reads/writes, which is why it has real unit tests (`tests/test_srs.py`) that run in under 3 seconds with no database or network needed.

---

## Structured output + retry-on-malformed-JSON (`services/llm_client.py`)

**Layman**: LLMs sometimes don't follow instructions perfectly and return text that isn't valid JSON even when asked for JSON. Rather than crashing, the app asks the same model to fix its own mistake once before giving up and trying a different model.

**Technical**: Every LLM call site asks for `response_format={"type": "json_object"}` and validates the response against a Pydantic schema (`MCQPayload`, `FreeTextPayload`, `GradingResult`, `RagExplanationLLMResult`). On a `ValidationError`/`JSONDecodeError`, it appends a short "that wasn't valid JSON matching the schema, fix it" message and retries the *same* model (bounded by `max_retries_per_model`, default 2) before moving to the next model in the fallback chain. This reuses the exact same Pydantic validation machinery FastAPI itself uses for HTTP request bodies — one library, two jobs.

## The OpenRouter model fallback chain

**Layman**: Free-tier AI models can be flaky or rate-limited. Instead of hardcoding one model and hoping it's always available, the app tries a primary model first and automatically falls through a list of backups if it fails — configured entirely through environment variables, so swapping models never requires a code change.

**Technical**: `MODEL_PRIMARY` and `MODEL_FALLBACKS` (comma-separated) are read from env in `config.py`. `chat_completion_structured` iterates the model list; on `RateLimitError`/`APITimeoutError`/5xx it abandons that model immediately (no wasted retries against something that's actually down) and moves to the next. If every model in the chain fails, it raises `LLMAllModelsFailedError`, which every call site catches and turns into a graceful non-LLM fallback (a templated question, a keyword-overlap grading heuristic, or a raw un-rewritten RAG excerpt) — the learner never sees a raw 500 error because a free-tier model happened to be down.

## Caching generated lessons

**Layman**: Calling an AI model costs time and (for a real product) money. Rather than generating a brand-new question every single time, the app reuses a generated question up to 5 times before making a fresh one — enough variety that the same question doesn't feel stale, but far cheaper than generating on every request.

**Technical**: `lessons` is a durable, SQL-inspectable cache keyed by a hash of `(concept_id, difficulty_level, question_type, prompt_version)`. `generate_lesson_question` looks for a cached row with `usage_count < 5`; on a hit it increments `usage_count` and returns immediately (no LLM call at all); on a miss it generates fresh and inserts. Bumping `PROMPT_VERSION` invalidates the whole cache on a prompt-wording change without needing a migration.

---

## Why Streamlit instead of React

**Layman**: This project actually started as a polished React app (still sitting untouched in `archive_react_frontend/`, and it fully works — animations, a hand-drawn skill-tree path, the works). Partway through, the decision was made to rebuild the frontend in Streamlit instead. The backend needed **zero** changes for this — it was already a clean REST API that didn't care what called it.

**Technical**: Streamlit is a server-rendered Python framework: instead of a single-page app with client-side routing and component state (React Router, Zustand, Framer Motion), the whole script reruns top-to-bottom on every interaction, and "what screen/question am I on" lives in `st.session_state` on the server. This trades away:
- **Client-side animation** — Framer Motion's XP fly-ins, pulsing "due for review" rings, and spring-physics transitions have no real equivalent; Streamlit substitutes `st.balloons()`, `st.metric()` deltas, and CSS-in-`st.markdown` for a coarser but still legible set of gamification cues.
- **Client-side PostHog capture** (`posthog-js`) — replaced with **server-side capture** via the `posthog` Python SDK, using the user's UUID as the PostHog `distinct_id`. This is arguably more reliable (no ad-blockers, no lost events from a closed tab) at the cost of not automatically capturing browser/device metadata the JS SDK would.
- **True client-side routing/URLs** — Streamlit has no URL-per-screen; navigation is an internal state machine (`st.session_state["view"]`), which is the same idea a SPA's router holds, just without shareable URLs per screen.

What's unchanged: the entire backend (FastAPI, the LLM pipeline, the SRS engine, the DB schema, the RAG service) — proof that the "AI engineering" core of this project was decoupled from any particular frontend choice from the start.

---

## XP formula

**Layman**: Correct/good answers earn more XP the harder the question was and the better you did (a shaky pass earns less than a confident one), and wrong answers earn nothing.

**Technical**: `xp_service.xp_for_attempt(question_type, difficulty_level, quality)` — base XP differs by question type (free-text is worth more since it's harder to answer well: 15 vs. 10), plus `+2` per difficulty level above 1, all multiplied by `quality / 5` (so a quality-3 "barely passing" answer earns 60% of the full amount, quality-5 earns 100%). Anything below quality 3 (the same threshold `srs.py` uses to reset spaced-repetition progress) earns zero XP — the two systems agree on what "actually got it" means.
