import streamlit as st

from lib.analytics import track


def render_lesson_complete() -> None:
    data = st.session_state.get("lesson_complete_data")
    if not data:
        st.session_state["view"] = "learn"
        st.rerun()
        return

    if not st.session_state.get("_lesson_completed_tracked"):
        st.session_state["_lesson_completed_tracked"] = True
        track(
            st.session_state["user"]["id"],
            "lesson_completed",
            {"concept_id": data["concept_id"], "xp_earned": data["xp_earned"], "accuracy_pct": data["accuracy_pct"]},
        )
        st.balloons()

    st.markdown(f"## 🎉 Lesson complete: {data['concept_title']}")

    cols = st.columns(3)
    cols[0].metric("XP earned", f"+{data['xp_earned']}")
    cols[1].metric("Correct / good", f"{data['correct_count']}/{data['total_questions']}")
    cols[2].metric("Accuracy", f"{data['accuracy_pct']}%")

    if st.button("Continue", type="primary", use_container_width=True):
        st.session_state["lesson_complete_data"] = None
        st.session_state.pop("_lesson_completed_tracked", None)
        st.session_state.pop("_skilltree_tracked", None)  # re-track skill tree view with fresh mastery counts
        st.session_state["view"] = "learn"
        st.rerun()
