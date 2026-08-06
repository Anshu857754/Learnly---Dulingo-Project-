import streamlit as st

LESSON_LENGTH = 5

DEFAULTS = {
    "token": None,
    "user": None,
    "view": "learn",  # learn | lesson | lesson_complete | profile | leaderboard
    "lesson_concept_id": None,
    "lesson_concept_title": "",
    "lesson_question_index": 0,
    "current_lesson": None,
    "last_attempt": None,
    "lesson_stats": None,
    "lesson_complete_data": None,
}


def init_session_state() -> None:
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_lesson_stats() -> None:
    st.session_state["lesson_stats"] = {"xp_earned": 0, "correct_or_good": 0, "score_sum": 0}


def start_lesson(concept_id: int, concept_title: str) -> None:
    st.session_state["view"] = "lesson"
    st.session_state["lesson_concept_id"] = concept_id
    st.session_state["lesson_concept_title"] = concept_title
    st.session_state["lesson_question_index"] = 0
    st.session_state["current_lesson"] = None
    st.session_state["last_attempt"] = None
    reset_lesson_stats()
