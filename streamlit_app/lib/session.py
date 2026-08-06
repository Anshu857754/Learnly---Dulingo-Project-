import streamlit as st

LESSON_LENGTH = 5

DEFAULTS = {
    "token": None,
    "user": None,
    "view": "learn",  # learn | lesson | lesson_complete | profile | leaderboard
    "language": "en",  # en | hinglish -- language we speak; answers are accepted in either
    "lesson_concept_id": None,
    "lesson_concept_title": "",
    "lesson_question_index": 0,
    "current_lesson": None,
    "last_attempt": None,
    "lesson_stats": None,
    "lesson_complete_data": None,
    # Lesson ids already served in this lesson. Sent back on each generate call
    # so the backend's (concept, difficulty, type) cache can't hand us a
    # question the learner just answered.
    "seen_lesson_ids": [],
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
    st.session_state["seen_lesson_ids"] = []
    for key in ("_submitted_display", "_submitted_index", "_confirm_submit", "_pending_answer"):
        st.session_state.pop(key, None)
    reset_lesson_stats()


def language() -> str:
    return st.session_state.get("language", "en")
