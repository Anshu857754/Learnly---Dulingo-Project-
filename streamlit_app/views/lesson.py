import time

import streamlit as st

from lib.analytics import set_person_properties, track
from lib.api_client import ApiError, api_request
from lib.copy import t
from lib.session import LESSON_LENGTH, language, reset_lesson_stats
from views.language import render_language_popover


def render_lesson() -> None:
    concept_id = st.session_state["lesson_concept_id"]
    concept_title = st.session_state.get("lesson_concept_title", "")
    question_index = st.session_state["lesson_question_index"]

    _render_lesson_header(question_index)

    if st.session_state["current_lesson"] is None:
        _generate_question(concept_id, concept_title, question_index)
        if st.session_state["current_lesson"] is None:
            return  # generation failed; error + retry button already rendered

    lesson = st.session_state["current_lesson"]

    # Confirmed in the dialog on the previous run. Submitting out here rather
    # than inside the dialog keeps the "AI is grading…" spinner on the page
    # where the feedback will appear, instead of in a modal that is about to
    # close underneath it.
    pending_answer = st.session_state.pop("_pending_answer", None)
    if pending_answer is not None:
        _submit_answer(lesson, pending_answer)

    attempt = st.session_state["last_attempt"]

    st.caption(f"✨ Fresh question, just for you  ·  Difficulty {lesson['difficulty_level']}/5")
    st.markdown(f"### {lesson['question']}")

    is_mcq = lesson["question_type"] == "mcq"
    answer_key = _answer_key(question_index, lesson)

    if attempt is None:
        if is_mcq:
            st.radio(t("choose_one"), lesson["choices"], index=None, key=answer_key)
        else:
            st.text_area(t("explain_own_words"), key=answer_key, height=140, placeholder=t("answer_placeholder"))
            st.caption(t("any_language_hint"))
    else:
        _render_answered_state(lesson, attempt)

    if attempt is None:
        # Deliberately never disabled. A greyed-out button gives no reason for
        # being greyed out; an always-clickable one can answer "why can't I
        # submit?" in the dialog it opens.
        if st.button(t("check"), type="primary", use_container_width=True):
            st.session_state["_confirm_submit"] = True
            st.rerun()

        if st.session_state.get("_confirm_submit"):
            _open_submit_dialog(lesson, answer_key, is_mcq)
    else:
        _render_feedback(lesson, attempt)
        if st.button(t("continue"), type="primary", use_container_width=True):
            _advance(attempt)


def _answer_key(question_index: int, lesson: dict) -> str:
    """Widget key for this question's answer input.

    Keyed on the position in the lesson as well as the lesson id, because the
    backend cache can legitimately serve the same lesson id twice across a
    learner's history. Keying on lesson id alone meant the input came back
    pre-filled with an answer from a previous question -- which looked like the
    app had jumped backwards.
    """
    return f"answer_{question_index}_{lesson['lesson_id']}"


def _render_lesson_header(question_index: int) -> None:
    top_cols = st.columns([1, 6, 2])
    with top_cols[0]:
        if st.button("✕", key="exit_lesson", help="Exit lesson"):
            st.session_state["view"] = "learn"
            st.rerun()
    with top_cols[1]:
        # The bar fills with questions *completed*, so it only hits 100% on the
        # completion screen. The label counts the question being shown, 1-based,
        # so the last one reads "5 of 5" -- the old bare bar sat at 80% there
        # with nothing to say the lesson was about to end.
        st.progress(
            question_index / LESSON_LENGTH,
            text=t("question_counter", current=question_index + 1, total=LESSON_LENGTH),
        )
    with top_cols[2]:
        # Reachable mid-lesson, since the lesson renders its own chrome and no
        # top nav. Switching applies from the next question on; the current
        # question stays as it was generated.
        render_language_popover()


def _generate_question(concept_id: int, concept_title: str, question_index: int) -> None:
    with st.spinner("Generating your question…"):
        try:
            lesson = api_request(
                f"/api/lessons/{concept_id}/generate",
                method="POST",
                json={
                    "question_type": "auto",
                    "language": language(),
                    # Tell the backend what we've already been served this lesson
                    # so its cache doesn't hand back a question just answered.
                    "exclude_lesson_ids": st.session_state.get("seen_lesson_ids", []),
                },
            )
        except ApiError as exc:
            st.error(exc.message)
            if st.button("Try again"):
                st.rerun()
            return

    st.session_state["current_lesson"] = lesson
    st.session_state["seen_lesson_ids"] = [*st.session_state.get("seen_lesson_ids", []), lesson["lesson_id"]]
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


def _open_submit_dialog(lesson: dict, answer_key: str, is_mcq: bool) -> None:
    """Confirmation step between "Check" and grading.

    The title has to change with the language and with whether there is
    anything to submit, so the decorator is applied here rather than at import
    time. That is safe: Streamlit identifies the dialog's fragment by the
    wrapped function, not by its title.
    """
    raw = st.session_state.get(answer_key)
    has_answer = raw is not None and (not isinstance(raw, str) or raw.strip())
    title = t("confirm_title") if has_answer else t("empty_title")
    st.dialog(title)(_submit_dialog_body)(lesson, answer_key, is_mcq, has_answer)


def _submit_dialog_body(lesson: dict, answer_key: str, is_mcq: bool, has_answer: bool) -> None:
    if not has_answer:
        st.write(t("empty_body_mcq") if is_mcq else t("empty_body_text"))
        if st.button(t("empty_ok"), type="primary", use_container_width=True):
            st.session_state.pop("_confirm_submit", None)
            st.rerun()
        return

    answer = st.session_state[answer_key]
    st.write(t("confirm_body"))
    with st.container(border=True):
        st.caption(t("confirm_preview"))
        st.markdown(answer if is_mcq else answer.strip())

    cols = st.columns(2)
    with cols[0]:
        if st.button(t("confirm_no"), use_container_width=True):
            st.session_state.pop("_confirm_submit", None)
            st.rerun()
    with cols[1]:
        if st.button(t("confirm_yes"), type="primary", use_container_width=True):
            st.session_state.pop("_confirm_submit", None)
            # Copy the answer out of widget state into plain session state.
            # Streamlit drops the state of any widget that isn't rendered
            # during a run, and the submit path deliberately skips rendering
            # the input for one run -- so reading it back afterwards to show
            # "your answer" would come up empty.
            st.session_state["_submitted_display"] = answer
            st.session_state["_pending_answer"] = str(lesson["choices"].index(answer)) if is_mcq else answer
            st.rerun()


def _render_answered_state(lesson: dict, attempt: dict) -> None:
    """Once graded, show a static reveal instead of the interactive input.

    Reads the plain-session copies of the answer rather than the widget state,
    which Streamlit has already discarded by this point -- see the note where
    they're written in the confirmation dialog.
    """
    if lesson["question_type"] == "mcq":
        submitted_index = st.session_state.get("_submitted_index")
        correct_index = attempt.get("correct_index")
        for i, choice in enumerate(lesson["choices"]):
            if i == correct_index:
                st.success(f"✅ {choice}")
            elif i == submitted_index:
                st.error(f"❌ {choice}")
            else:
                st.markdown(f"- {choice}")
    else:
        st.text_area(t("your_answer"), value=st.session_state.get("_submitted_display", ""), disabled=True, height=140)


def _submit_answer(lesson: dict, answer_value: str) -> None:
    if lesson["question_type"] == "mcq":
        st.session_state["_submitted_index"] = int(answer_value)

    grading_label = "AI is grading your answer…" if lesson["question_type"] == "free_text" else "Checking…"
    with st.spinner(grading_label):
        try:
            result = api_request(
                "/api/attempts",
                method="POST",
                json={"lesson_id": lesson["lesson_id"], "answer": answer_value, "language": language()},
            )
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

    for key in ("_submitted_display", "_submitted_index", "_confirm_submit", "_pending_answer"):
        st.session_state.pop(key, None)

    st.rerun()
