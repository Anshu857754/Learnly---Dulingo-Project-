import streamlit as st

from lib.api_client import clear_token
from lib.copy import t
from views.language import render_language_popover


def render_top_nav() -> None:
    user = st.session_state["user"]

    header_cols = st.columns([3, 1, 1, 1])
    header_cols[0].markdown("### 🧠 Learnly")
    header_cols[1].metric(f"🔥 {t('streak')}", user["current_streak"])
    header_cols[2].metric("✨ XP", user["total_xp"])
    with header_cols[3]:
        st.write("")
        if st.button(t("log_out"), use_container_width=True):
            clear_token()
            st.session_state["view"] = "learn"
            st.rerun()

    nav_items = [("learn", "🧭 Learn"), ("leaderboard", "🏆 Leaderboard"), ("profile", "👤 Profile")]
    nav_cols = st.columns([*[1] * len(nav_items), 1])
    for col, (key, label) in zip(nav_cols, nav_items):
        with col:
            is_active = st.session_state["view"] == key
            if st.button(label, use_container_width=True, type="primary" if is_active else "secondary"):
                st.session_state["view"] = key
                st.rerun()

    # Sets the language the app and the AI write back in. It has no bearing on
    # what the learner may type -- answers in Hinglish are graded on
    # understanding either way -- so it's a display preference, not a mode.
    with nav_cols[-1]:
        render_language_popover()

    st.divider()
