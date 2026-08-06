"""AI-generated adaptive lessons, with a durable DB-backed cache so identical
(concept, difficulty, question_type) requests don't repeatedly pay for a
fresh LLM call, and a non-LLM fallback so a demo never shows a raw error if
every model in the OpenRouter chain is down.
"""

from __future__ import annotations

import hashlib
import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.concept import Concept
from app.models.knowledge import KnowledgeDocument
from app.models.lesson import Lesson, QuestionType
from app.schemas.lesson import FreeTextPayload, LessonPublic, MCQPayload
from app.services.llm_client import LLMAllModelsFailedError, chat_completion_structured

PROMPT_VERSION = "v1"
MAX_CACHE_REUSE = 5  # a cached question is served up to this many times before we generate a fresh one
FALLBACK_MODEL_TAG = "fallback-canary"

MCQ_SYSTEM_PROMPT = (
    "You are an AI curriculum designer writing multiple-choice quiz questions for an "
    "app that teaches AI/ML concepts. Questions must be self-contained, unambiguous, "
    "and have exactly one clearly correct choice among 4 options. Vary the phrasing, "
    "scenario, or example each time so a learner revisiting this concept sees something "
    "fresh rather than a repeated question."
)

FREE_TEXT_SYSTEM_PROMPT = (
    "You are an AI curriculum designer writing 'explain in your own words' short-answer "
    "questions for an app that teaches AI/ML concepts. Alongside the question, provide a "
    "grading rubric: 2-4 concise key points a correct answer should mention. Also provide "
    "one sample ideal answer."
)


def _prompt_hash(concept_id: int, difficulty_level: int, question_type: str) -> str:
    raw = f"{PROMPT_VERSION}:{concept_id}:{difficulty_level}:{question_type}"
    return hashlib.sha256(raw.encode()).hexdigest()


def resolve_question_type(requested: str) -> str:
    if requested in (QuestionType.MCQ, QuestionType.FREE_TEXT):
        return requested
    # "auto": weighted toward MCQ since it's faster to answer and grade instantly;
    # free-text shows up often enough to exercise the AI-grading differentiator.
    return random.choices([QuestionType.MCQ, QuestionType.FREE_TEXT], weights=[70, 30])[0]


def _grounding_text(db: Session, concept: Concept) -> str:
    doc = db.scalar(select(KnowledgeDocument).where(KnowledgeDocument.concept_id == concept.id))
    return doc.content if doc else concept.summary


_MCQ_PHRASING_TEMPLATES = [
    "Which statement best describes '{title}'?",
    "A colleague asks you to explain '{title}' in one sentence. Which of these is correct?",
    "Which of the following is the most accurate description of '{title}'?",
    "You're reviewing study notes on '{title}'. Which statement is true?",
]

_MCQ_DISTRACTOR_POOL = [
    "It is a type of database index",
    "It is a hardware component in a GPU",
    "It is unrelated to machine learning",
    "It is a networking protocol used between servers",
    "It is a file format for storing images",
    "It is a step in compiling source code",
]

_FREE_TEXT_PHRASING_TEMPLATES = [
    "In your own words, explain what '{title}' means and why it matters.",
    "How would you explain '{title}' to someone new to AI?",
    "Describe '{title}' and give a reason it's useful in practice.",
]


def _fallback_payload(concept: Concept, question_type: str) -> dict:
    """Used only if every model in the OpenRouter chain fails. Deliberately
    varied (random phrasing + shuffled distractors) rather than one fixed
    template, so repeated fallback use during an outage doesn't look frozen.
    Still far less rich than real LLM generation -- see FALLBACK_MODEL_TAG,
    which callers use to make sure these rows are never cached/reused."""
    if question_type == QuestionType.MCQ:
        question = random.choice(_MCQ_PHRASING_TEMPLATES).format(title=concept.title)
        distractors = random.sample(_MCQ_DISTRACTOR_POOL, k=3)
        correct_statement = concept.summary or concept.title
        choices = [correct_statement, *distractors]
        correct_index = random.randrange(4)
        choices[0], choices[correct_index] = choices[correct_index], choices[0]

        return MCQPayload(
            question=question,
            choices=choices,
            correct_index=correct_index,
            explanation_seed=concept.summary,
        ).model_dump()

    question = random.choice(_FREE_TEXT_PHRASING_TEMPLATES).format(title=concept.title)
    return FreeTextPayload(
        question=question,
        rubric=concept.summary or concept.title,
        sample_answer=concept.summary,
    ).model_dump()


def generate_lesson_question(db: Session, concept: Concept, difficulty_level: int, question_type: str) -> Lesson:
    question_type = resolve_question_type(question_type)
    prompt_hash = _prompt_hash(concept.id, difficulty_level, question_type)

    # Fallback-generated rows are deliberately excluded from cache reuse: they're
    # cheap to regenerate (no LLM call), and reusing one repeatedly is exactly
    # what made a single fallback question look "frozen" during an LLM outage.
    cached = db.scalar(
        select(Lesson)
        .where(
            Lesson.prompt_hash == prompt_hash,
            Lesson.usage_count < MAX_CACHE_REUSE,
            Lesson.model_used != FALLBACK_MODEL_TAG,
        )
        .order_by(Lesson.usage_count.asc())
        .limit(1)
    )
    if cached is not None:
        cached.usage_count += 1
        db.flush()
        return cached

    grounding = _grounding_text(db, concept)
    user_prompt = (
        f"Concept: {concept.title}\n"
        f"Target difficulty (1=beginner, 5=advanced): {difficulty_level}\n"
        f"Grounding material:\n{grounding}"
    )

    model_used: str | None
    try:
        if question_type == QuestionType.MCQ:
            parsed, model_used = chat_completion_structured(MCQ_SYSTEM_PROMPT, user_prompt, MCQPayload)
        else:
            parsed, model_used = chat_completion_structured(FREE_TEXT_SYSTEM_PROMPT, user_prompt, FreeTextPayload)
        payload = parsed.model_dump()
    except LLMAllModelsFailedError:
        payload = _fallback_payload(concept, question_type)
        model_used = FALLBACK_MODEL_TAG

    lesson = Lesson(
        concept_id=concept.id,
        difficulty_level=difficulty_level,
        question_type=question_type,
        question_payload=payload,
        model_used=model_used,
        prompt_hash=prompt_hash,
        usage_count=1,
    )
    db.add(lesson)
    db.flush()
    return lesson


def to_public(lesson: Lesson) -> LessonPublic:
    payload = lesson.question_payload
    choices = payload.get("choices") if lesson.question_type == QuestionType.MCQ else None
    return LessonPublic(
        lesson_id=lesson.id,
        concept_id=lesson.concept_id,
        question_type=lesson.question_type,
        difficulty_level=lesson.difficulty_level,
        question=payload["question"],
        choices=choices,
    )
