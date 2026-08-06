# Pitch Deck Content

*(3–5 slides, written so each `##` heading is one slide. Paste directly into your deck tool of choice.)*

---

## Slide 1 — The Problem

Most "learn AI concepts" apps are one of two things: a static quiz with a hardcoded question bank that gets stale after one pass, or a chatbot that answers whatever you ask with no structure, no memory of what you actually know, and no way to check if it's telling the truth.

Neither teaches the way Duolingo actually works: bite-sized, adaptive, and built around *forgetting curves* — showing you the right thing at the right time, not just a pile of content.

---

## Slide 2 — The Solution: Learnly

A Duolingo-style learning path for AI/ML engineering concepts — 23 concepts across 6 units, from "what is machine learning" to "RAG" to "LLM agents and evaluation" — with four things that make it more than a quiz app:

1. **AI-generated lessons** — every question is written by an LLM per concept and difficulty, not pulled from a fixed bank.
2. **AI-graded free-text answers** — explain a concept in your own words, get a real score and feedback, not just right/wrong.
3. **A real spaced-repetition engine** — a deterministic mastery algorithm (SM-2 family) decides what you review and when, exactly like Anki/Duolingo's real system.
4. **Grounded, cited explanations** — wrong answers get explained from a curated knowledge base with a visible source, not an unverified AI guess.

Wired up with PostHog for full funnel/retention analytics.

---

## Slide 3 — How It Works

```
Streamlit UI  →  FastAPI backend  →  Postgres + pgvector
                       │
                       ├── OpenRouter (LLM: generation, grading, explanation)
                       └── fastembed (local embeddings, no API cost)
```

- **Generation**: LLM writes a question grounded in a curated knowledge-base doc → cached in the DB, reused a few times before regenerating (cost/latency control).
- **Grading**: MCQ is exact-match; free-text is graded by an LLM against a rubric.
- **Mastery**: a quality score (0–5) — the *only* thing the LLM contributes here — feeds a plain, unit-tested spaced-repetition algorithm that decides your next review date and difficulty.
- **Explanation**: wrong answers trigger a pgvector similarity search over the knowledge base; the LLM explains using *only* the retrieved excerpts, cited.
- Every LLM call has a model-fallback chain and a non-LLM graceful fallback — the app works even with zero API budget.

---

## Slide 4 — What Makes This Different

| | Typical quiz-app submission | Learnly |
|---|---|---|
| Questions | Static bank | LLM-generated per concept/difficulty, cached |
| Free-text grading | Not usually present | LLM-graded with feedback |
| Difficulty | Fixed or manual | Deterministic SM-2 mastery engine |
| Explanations | Generic/absent | RAG-grounded with citations |
| Analytics | Default pageviews | Full custom event taxonomy in PostHog |

The backend is a clean REST API with zero frontend assumptions — proven by rebuilding the entire frontend (React → Streamlit) mid-build with **zero backend changes**.

---

## Slide 5 — What I'd Do Next

1. Deploy (Neon + Render + Streamlit Community Cloud — deliberately deferred for this submission, plan is written).
2. A real XP-history endpoint (`xp_ledger` already logs everything needed) to replace the current interpolated profile chart.
3. Leagues/promotion-demotion on the leaderboard, matching Duolingo's actual retention mechanic.
4. An LLM-as-judge evaluation harness that nightly checks generated-question quality hasn't drifted.
5. Swap JWT-only auth for refresh tokens + session revocation for a real multi-device product.
