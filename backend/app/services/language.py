"""Learner language preference (English vs Hinglish).

Two separate things are going on here, and keeping them apart matters:

1. What language *we* write in -- questions, grading feedback, explanations.
   That follows the learner's chosen preference.
2. What language the *learner* writes in. That is always their choice,
   regardless of the preference above. Someone with the app set to English may
   still answer a free-text question in Hinglish or Devanagari, and scoring
   that down would be grading language instead of understanding.

So `response_instruction` is preference-driven, while `ANSWER_LANGUAGE_NOTE` is
unconditional and belongs in every prompt that reads a learner's own words.
"""

from __future__ import annotations

from typing import Literal

Language = Literal["en", "hinglish"]

DEFAULT_LANGUAGE: Language = "en"

ANSWER_LANGUAGE_NOTE = (
    "The learner may write in English, in Hinglish (Hindi written in the Latin script, freely "
    "mixed with English), or in Devanagari Hindi. All of these are equally acceptable. Judge ONLY "
    "the conceptual understanding the answer shows -- never lower the score for language choice, "
    "spelling, grammar, or code-mixing, and never tell the learner to switch languages."
)

_RESPONSE_INSTRUCTIONS: dict[str, str] = {
    "en": "Write your response in clear, simple English.",
    "hinglish": (
        "Write your response in Hinglish: conversational Hindi in the Latin script, mixed "
        "naturally with English, the way an Indian engineer would explain something to a friend. "
        "Keep technical terms (gradient descent, overfitting, attention, embedding, and so on) in "
        "English instead of translating them -- that is how practitioners actually say them. Do "
        "not use Devanagari script, and keep the tone warm and encouraging."
    ),
}


def normalize(language: str | None) -> Language:
    """Map anything unrecognised back to the default rather than 400-ing.

    A stale client sending an unknown code should get an English lesson, not a
    failed request in the middle of a learner's session.
    """
    if language in _RESPONSE_INSTRUCTIONS:
        return language  # type: ignore[return-value]
    return DEFAULT_LANGUAGE


def response_instruction(language: str | None) -> str:
    return _RESPONSE_INSTRUCTIONS[normalize(language)]
