import time

import streamlit as st

from lib.analytics import set_person_properties, track
from lib.api_client import ApiError, api_request
from lib.session import LESSON_LENGTH, reset_lesson_stats


def render_lesson() -> None:
    concept_id = st.session_state["lesson_concept_id"]
    concept_title = st.session_state.get("lesson_concept_title", "")
    question_index = st.session_state["lesson_question_index"]

    top_cols = st.columns([1, 8])
    with top_cols[0]:
        if st.button("✕", key="exit_lesson", help="Exit lesson"):
            st.session_state["view"] = "learn"
            st.rerun()
    with top_cols[1]:
        st.progress(question_index / LESSON_LENGTH)

    if st.session_state["current_lesson"] is None:
        _generate_question(concept_id, concept_title, question_index)
        if st.session_state["current_lesson"] is None:
            return  # generation failed; error + retry button already rendered

    lesson = st.session_state["current_lesson"]
    attempt = st.session_state["last_attempt"]

    st.caption(f"✨ Fresh question, just for you  ·  Difficulty {lesson['difficulty_level']}/5")
    st.markdown(f"### {lesson['question']}")

    is_mcq = lesson["question_type"] == "mcq"
    answer_key = f"answer_{lesson['lesson_id']}"

    selected_choice = None
    if attempt is None:
        if is_mcq:
            selected_choice = st.radio("Choose one:", lesson["choices"], index=None, key=answer_key)
        else:
            st.text_area("Explain it in your own words:", key=answer_key, height=140)
    else:
        _render_answered_state(lesson, attempt)

    if attempt is None:
        if is_mcq:
            can_submit = selected_choice is not None
        else:
            can_submit = bool(st.session_state.get(answer_key, "").strip())

        if st.button("Check", type="primary", disabled=not can_submit, use_container_width=True):
            answer_value = str(lesson["choices"].index(selected_choice)) if is_mcq else st.session_state[answer_key]
            _submit_answer(lesson, answer_value)
    else:
        _render_feedback(lesson, attempt)
        if st.button("Continue", type="primary", use_container_width=True):
            _advance(attempt)


def _generate_question(concept_id: int, concept_title: str, question_index: int) -> None:
    spinner_label = "Generating your question…"
    with st.spinner(spinner_label):
        try:
            lesson = api_request(f"/api/lessons/{concept_id}/generate", method="POST", json={"question_type": "auto"})
        except ApiError as exc:
            st.error(exc.message)
            if st.button("Try again"):
                st.rerun()
            return

    st.session_state["current_lesson"] = lesson
    st.session_state["_question_started_at"] = time.time()
    if question_index == 0:
        track(
            st.session_state["user"]["id"],
            "lesson_started",
            {
                "concept_id": concept_id,
                "concept_name": concept_title,
                "difficulty": lesson["difficulty_level"],
                "is_review": False,
            },
        )


def _render_answered_state(lesson: dict, attempt: dict) -> None:
    """Once graded, show a static reveal instead of the interactive input."""
    if lesson["question_type"] == "mcq":
        submitted_index = st.session_state.get(f"_submitted_index_{lesson['lesson_id']}")
        correct_index = attempt.get("correct_index")
        for i, choice in enumerate(lesson["choices"]):
            if i == correct_index:
                st.success(f"✅ {choice}")
            elif i == submitted_index:
                st.error(f"❌ {choice}")
            else:
                st.markdown(f"- {choice}")
    else:
        st.text_area("Your answer:", value=st.session_state.get(f"answer_{lesson['lesson_id']}", ""), disabled=True, height=140)


def _submit_answer(lesson: dict, answer_value: str) -> None:
    if lesson["question_type"] == "mcq":
        st.session_state[f"_submitted_index_{lesson['lesson_id']}"] = int(answer_value)

    grading_label = "AI is grading your answer…" if lesson["question_type"] == "free_text" else "Checking…"
    with st.spinner(grading_label):
        try:
            result = api_request("/api/attempts", method="POST", json={"lesson_id": lesson["lesson_id"], "answer": answer_value})
        except ApiError as exc:
            st.error(exc.message)
            return

    _handle_attempt_result(lesson, result)
    st.rerun()


def _handle_attempt_result(lesson: dict, result: dict) -> None:
    user = st.session_state["user"]
    started_at = st.session_state.get("_question_started_at", time.time())
    time_taken_ms = int((time.time() - started_at) * 1000)

    track(
        user["id"],
        "question_answered",
        {
            "concept_id": st.session_state["lesson_concept_id"],
            "question_type": lesson["question_type"],
            "correct": result.get("is_correct"),
            "ai_score": result.get("score"),
            "time_taken_ms": time_taken_ms,
        },
    )

    previous_streak = user["current_streak"]
    if result["new_streak"] > previous_streak:
        st.session_state["_celebrate_streak"] = True
        track(
            user["id"],
            "streak_incremented",
            {"new_streak_count": result["new_streak"], "previous_streak_count": previous_streak},
        )

    user["total_xp"] += result["xp_awarded"]
    user["current_streak"] = result["new_streak"]
    user["longest_streak"] = max(user["longest_streak"], result["new_streak"])
    set_person_properties(
        user["id"],
        {"total_xp": user["total_xp"], "current_streak": user["current_streak"], "longest_streak": user["longest_streak"]},
    )

    explanation = result.get("explanation")
    if explanation:
        sources = explanation.get("sources") or []
        track(
            user["id"],
            "ai_explanation_viewed",
            {
                "concept_id": st.session_state["lesson_concept_id"],
                "source_id": sources[0]["document_title"] if sources else "unknown",
            },
        )

    st.session_state["last_attempt"] = result


def _render_feedback(lesson: dict, attempt: dict) -> None:
    if lesson["question_type"] == "mcq":
        if attempt.get("is_correct"):
            msg = "✅ Nice! That's correct."
            if attempt["xp_awarded"]:
                msg += f"  +{attempt['xp_awarded']} XP"
            st.success(msg)
        else:
            st.error("❌ Not quite.")
    else:
        score_pct = round((attempt.get("score") or 0) * 100)
        band = "Excellent" if score_pct >= 80 else "Good" if score_pct >= 60 else "Getting there" if score_pct >= 30 else "Needs work"
        body = f"🤖 **AI graded — {band} · {score_pct}/100**\n\n{attempt.get('ai_feedback', '')}"
        if attempt["xp_awarded"]:
            body += f"\n\n+{attempt['xp_awarded']} XP"
        st.info(body)

    explanation = attempt.get("explanation")
    if explanation:
        with st.expander("💡 Why? (grounded explanation)", expanded=True):
            st.write(explanation["text"])
            seen_titles = set()
            citation_num = 0
            for source in explanation.get("sources", []):
                if source["document_title"] in seen_titles:
                    continue
                seen_titles.add(source["document_title"])
                citation_num += 1
                st.caption(f"[{citation_num}] **{source['document_title']}** — {source['excerpt'][:220]}…")

    if st.session_state.pop("_celebrate_streak", False):
        st.balloons()


def _advance(attempt: dict) -> None:
    score = attempt.get("score")
    if score is None:
        score = 1.0 if attempt.get("is_correct") else 0.0

    if st.session_state["lesson_stats"] is None:
        reset_lesson_stats()
    stats = st.session_state["lesson_stats"]
    stats["xp_earned"] += attempt["xp_awarded"]
    stats["correct_or_good"] += 1 if score >= 0.6 else 0
    stats["score_sum"] += score

    next_index = st.session_state["lesson_question_index"] + 1
    if next_index >= LESSON_LENGTH:
        st.session_state["lesson_complete_data"] = {
            "concept_id": st.session_state["lesson_concept_id"],
            "concept_title": st.session_state.get("lesson_concept_title", ""),
            "unit_id": None,
            "xp_earned": stats["xp_earned"],
            "correct_count": stats["correct_or_good"],
            "total_questions": LESSON_LENGTH,
            "accuracy_pct": round(stats["score_sum"] / LESSON_LENGTH * 100),
            "new_streak": attempt["new_streak"],
        }
        st.session_state["view"] = "lesson_complete"
        st.session_state.pop("_lesson_completed_tracked", None)
    else:
        st.session_state["lesson_question_index"] = next_index
        st.session_state["current_lesson"] = None
        st.session_state["last_attempt"] = None

    st.rerun()
