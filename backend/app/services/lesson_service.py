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
from app.services.language import normalize as normalize_language
from app.services.language import response_instruction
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


def _prompt_hash(concept_id: int, difficulty_level: int, question_type: str, language: str) -> str:
    # Language is part of the key: an English and a Hinglish question are
    # different questions, so they must not share a cache entry.
    raw = f"{PROMPT_VERSION}:{concept_id}:{difficulty_level}:{question_type}:{language}"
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


_MCQ_PHRASING_TEMPLATES = {
    "en": [
        "Which statement best describes '{title}'?",
        "A colleague asks you to explain '{title}' in one sentence. Which of these is correct?",
        "Which of the following is the most accurate description of '{title}'?",
        "You're reviewing study notes on '{title}'. Which statement is true?",
        "Someone claims they understand '{title}'. Which statement would prove they actually do?",
        "Pick the option that correctly completes: '{title}' is…",
    ],
    "hinglish": [
        "'{title}' ko sabse sahi tarike se kaunsa statement describe karta hai?",
        "Ek colleague aapse '{title}' ek line mein samajhne ko keh raha hai. Inmein se kaunsa sahi hai?",
        "'{title}' ke baare mein neeche diye options mein se kaunsa accurate hai?",
        "Aap '{title}' ke notes revise kar rahe hain. Kaunsa statement true hai?",
        "Kisi ne kaha ki use '{title}' samajh aa gaya. Kaunsa statement isko prove karega?",
        "Sahi option chuniye: '{title}' matlab…",
    ],
}

_MCQ_DISTRACTOR_POOL = {
    "en": [
        "It is a type of database index",
        "It is a hardware component in a GPU",
        "It is unrelated to machine learning",
        "It is a networking protocol used between servers",
        "It is a file format for storing images",
        "It is a step in compiling source code",
    ],
    "hinglish": [
        "Ye ek type ka database index hai",
        "Ye GPU ke andar ka ek hardware component hai",
        "Iska machine learning se koi lena-dena nahi hai",
        "Ye servers ke beech use hone wala networking protocol hai",
        "Ye images store karne ka ek file format hai",
        "Ye source code compile karne ka ek step hai",
    ],
}

_FREE_TEXT_PHRASING_TEMPLATES = {
    "en": [
        "In your own words, explain what '{title}' means and why it matters.",
        "How would you explain '{title}' to someone new to AI?",
        "Describe '{title}' and give a reason it's useful in practice.",
        "What problem does '{title}' solve? Explain in your own words.",
        "Explain '{title}' with a simple example of your own.",
        "If you had to teach '{title}' in two sentences, what would you say?",
    ],
    "hinglish": [
        "Apne shabdon mein bataiye ki '{title}' kya hai aur ye important kyun hai.",
        "'{title}' ko aap kisi AI beginner ko kaise samjhayenge?",
        "'{title}' describe kijiye aur ek reason bataiye ki ye practice mein useful kyun hai.",
        "'{title}' kaunsi problem solve karta hai? Apne words mein likhiye.",
        "'{title}' ko apne ek simple example ke saath samjhaiye.",
        "Agar aapko '{title}' do lines mein padhana ho, to kya kahenge?",
    ],
}


def _fallback_payload(concept: Concept, question_type: str, language: str, variant_index: int) -> dict:
    """Used only if every model in the OpenRouter chain fails.

    `variant_index` is how many questions the learner has already seen in this
    lesson, and it *rotates* the phrasing rather than picking at random. Random
    choice was the bug: over a 5-question lesson it happily served the same
    phrasing twice in a row, which reads to the learner as the app repeating a
    question it already asked. Rotation makes the first six distinct by
    construction. Distractors are still shuffled per call for variety.

    Still far less rich than real LLM generation -- see FALLBACK_MODEL_TAG,
    which callers use to make sure these rows are never cached/reused.
    """
    if question_type == QuestionType.MCQ:
        templates = _MCQ_PHRASING_TEMPLATES[language]
        question = templates[variant_index % len(templates)].format(title=concept.title)
        distractors = random.sample(_MCQ_DISTRACTOR_POOL[language], k=3)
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

    templates = _FREE_TEXT_PHRASING_TEMPLATES[language]
    question = templates[variant_index % len(templates)].format(title=concept.title)
    return FreeTextPayload(
        question=question,
        rubric=concept.summary or concept.title,
        sample_answer=concept.summary,
    ).model_dump()


def generate_lesson_question(
    db: Session,
    concept: Concept,
    difficulty_level: int,
    question_type: str,
    language: str = "en",
    exclude_lesson_ids: list[int] | None = None,
) -> Lesson:
    question_type = resolve_question_type(question_type)
    language = normalize_language(language)
    exclude_lesson_ids = exclude_lesson_ids or []
    prompt_hash = _prompt_hash(concept.id, difficulty_level, question_type, language)

    # Fallback-generated rows are deliberately excluded from cache reuse: they're
    # cheap to regenerate (no LLM call), and reusing one repeatedly is exactly
    # what made a single fallback question look "frozen" during an LLM outage.
    #
    # `exclude_lesson_ids` covers a second, subtler repeat. The cache key is
    # (concept, difficulty, question_type) and all three hold steady across a
    # single 5-question lesson, so back-to-back questions hit the same key and
    # a row with usage_count still under the cap was handed straight back --
    # the learner got a question they had just answered. Excluding what they
    # have already seen this session forces the next-least-used row, or a
    # freshly generated one when every candidate is used up.
    conditions = [
        Lesson.prompt_hash == prompt_hash,
        Lesson.usage_count < MAX_CACHE_REUSE,
        Lesson.model_used != FALLBACK_MODEL_TAG,
    ]
    if exclude_lesson_ids:
        conditions.append(Lesson.id.notin_(exclude_lesson_ids))

    cached = db.scalar(select(Lesson).where(*conditions).order_by(Lesson.usage_count.asc()).limit(1))
    if cached is not None:
        cached.usage_count += 1
        db.flush()
        return cached

    grounding = _grounding_text(db, concept)
    user_prompt = (
        f"Concept: {concept.title}\n"
        f"Target difficulty (1=beginner, 5=advanced): {difficulty_level}\n"
        f"{response_instruction(language)}\n"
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
        payload = _fallback_payload(concept, question_type, language, variant_index=len(exclude_lesson_ids))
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
