import streamlit as st

from lib.analytics import track
from lib.api_client import ApiError, api_request
from lib.copy import band_for, t
from lib.session import start_lesson

# Mirrors UNLOCK_SCORE_THRESHOLD in the backend's srs module. The backend is
# still the authority -- this only decides which action to lead with, so that
# "Move to next" isn't offered as the obvious step when there is nothing behind
# it yet.
UNLOCK_THRESHOLD_PCT = 40


def render_lesson_complete() -> None:
    data = st.session_state.get("lesson_complete_data")
    if not data:
        st.session_state["view"] = "learn"
        st.rerun()
        return

    band = band_for(data["accuracy_pct"])

    if not st.session_state.get("_lesson_completed_tracked"):
        st.session_state["_lesson_completed_tracked"] = True
        track(
            st.session_state["user"]["id"],
            "lesson_completed",
            {"concept_id": data["concept_id"], "xp_earned": data["xp_earned"], "accuracy_pct": data["accuracy_pct"]},
        )
        # Balloons are a reward, so they're earned rather than automatic --
        # firing them over a 1/5 reads as the app not having read the room.
        if data["accuracy_pct"] >= 80:
            st.balloons()

    st.markdown(
        f"<div style='text-align:center;margin-bottom:0.5rem;'>"
        f"<div style='font-size:56px;line-height:1;'>{band['emoji']}</div>"
        f"<h2 style='margin:0.4rem 0 0.2rem;'>{band['title']}</h2>"
        f"<div style='color:#666;'>{t('lesson_complete')} — {data['concept_title']}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        f"<h3 style='text-align:center;margin:0.8rem 0;'>"
        f"{t('score_line', correct=data['correct_count'], total=data['total_questions'])}</h3>",
        unsafe_allow_html=True,
    )

    {"success": st.success, "info": st.info, "warning": st.warning}[band["tone"]](band["body"])

    cols = st.columns(3)
    cols[0].metric(t("xp_earned"), f"+{data['xp_earned']}")
    cols[1].metric(t("accuracy"), f"{data['accuracy_pct']}%")
    cols[2].metric(f"🔥 {t('streak')}", data["new_streak"])

    st.write("")
    unlocked = data["accuracy_pct"] > UNLOCK_THRESHOLD_PCT

    action_cols = st.columns(2)
    with action_cols[0]:
        if st.button(
            t("practice_again"),
            type="secondary" if unlocked else "primary",
            use_container_width=True,
            help=t("practice_again_help"),
        ):
            _clear_completion_state()
            start_lesson(data["concept_id"], data["concept_title"])
            st.rerun()
    with action_cols[1]:
        if st.button(
            t("move_next"),
            type="primary" if unlocked else "secondary",
            use_container_width=True,
            disabled=not unlocked,
            help=t("move_next_help"),
        ):
            _move_to_next(data)

    # Always stated, never left to be inferred from a greyed-out button.
    st.caption(t("unlocked_hint") if unlocked else t("unlock_hint", pct=UNLOCK_THRESHOLD_PCT))


def _move_to_next(data: dict) -> None:
    """Ask the SRS what to do next and go straight there.

    Sending the learner back to the skill tree to hunt for the next tile is the
    one place this app already knows the answer -- `/api/next` is the same
    endpoint behind the "Continue" button on the tree.
    """
    with st.spinner("Finding what's next for you…"):
        try:
            next_data = api_request("/api/next")
        except ApiError as exc:
            st.error(exc.message)
            return

    track(
        st.session_state["user"]["id"],
        "what_next_requested",
        {
            "returned_concept_id": next_data["concept"]["id"] if next_data["concept"] else None,
            "reason": next_data["reason"],
        },
    )

    _clear_completion_state()

    if next_data["concept"]:
        start_lesson(next_data["concept"]["id"], next_data["concept"]["title"])
    else:
        # Nothing due: drop back to the tree, which shows the caught-up state.
        st.session_state["view"] = "learn"
        st.toast(t("all_caught_up"))

    st.rerun()


def _clear_completion_state() -> None:
    st.session_state["lesson_complete_data"] = None
    st.session_state.pop("_lesson_completed_tracked", None)
    st.session_state.pop("_skilltree_tracked", None)  # re-track skill tree view with fresh mastery counts
