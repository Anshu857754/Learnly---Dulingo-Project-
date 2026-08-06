"""Answer grading: exact-match for MCQ, LLM-graded for free-text.

The free-text path is one of the four AI-engineering differentiators -- an
LLM reads the learner's own-words explanation against a rubric and returns a
score plus feedback. If the LLM chain is unavailable, we degrade to a naive
keyword-overlap heuristic rather than failing the request outright.
"""

from __future__ import annotations

import re

from app.models.lesson import Lesson
from app.schemas.grading import GradingResult
from app.services.llm_client import LLMAllModelsFailedError, chat_completion_structured

GRADING_SYSTEM_PROMPT = (
    "You are grading a learner's free-text explanation of an AI/ML concept against a "
    "rubric of key points. Be encouraging but honest -- do not inflate the score. "
    "Score 0.0 if the answer is blank, off-topic, or shows no understanding."
)

_WORD_RE = re.compile(r"[a-zA-Z]{4,}")


def grade_mcq(lesson: Lesson, answer: str) -> tuple[bool, float]:
    payload = lesson.question_payload
    try:
        selected_index = int(answer.strip())
    except (TypeError, ValueError):
        selected_index = -1

    is_correct = selected_index == payload["correct_index"]
    return is_correct, (1.0 if is_correct else 0.0)


def _fallback_keyword_grade(payload: dict, user_answer: str) -> GradingResult:
    rubric_terms = set(w.lower() for w in _WORD_RE.findall(payload.get("rubric", "")))
    answer_terms = set(w.lower() for w in _WORD_RE.findall(user_answer))
    if not rubric_terms:
        return GradingResult(score=0.0, feedback="Unable to grade automatically right now.", matched_points=[])

    overlap = rubric_terms & answer_terms
    score = len(overlap) / len(rubric_terms)
    feedback = (
        "Automatic AI grading was temporarily unavailable, so this is a rough keyword-based "
        "estimate rather than a full review of your explanation."
    )
    return GradingResult(score=round(score, 2), feedback=feedback, matched_points=sorted(overlap))


def grade_free_text(lesson: Lesson, user_answer: str) -> tuple[GradingResult, str]:
    payload = lesson.question_payload
    user_prompt = (
        f"Question: {payload['question']}\n"
        f"Rubric (key points expected in a good answer): {payload['rubric']}\n"
        f"Learner's answer: {user_answer or '(blank)'}\n\n"
        "Score 0.0-1.0 based on how many rubric points are covered and how correct the "
        "answer is. Give 1-2 sentences of specific, constructive feedback."
    )
    try:
        parsed, model_used = chat_completion_structured(GRADING_SYSTEM_PROMPT, user_prompt, GradingResult)
        return parsed, model_used
    except LLMAllModelsFailedError:
        return _fallback_keyword_grade(payload, user_answer), "fallback-heuristic"
