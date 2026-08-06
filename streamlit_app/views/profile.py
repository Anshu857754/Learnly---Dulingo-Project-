import streamlit as st

from lib.api_client import ApiError, api_request


def render_profile() -> None:
    try:
        data = api_request("/api/profile")
    except ApiError as exc:
        st.error(exc.message)
        return

    st.markdown(f"## {data['display_name']}")
    st.caption(f"Joined {data['joined_at'][:10]}")

    cols = st.columns(2)
    cols[0].metric("🔥 Current streak", data["current_streak"])
    cols[1].metric("🏅 Best streak", data["longest_streak"])

    st.markdown("**Concepts mastered**")
    total = max(data["concepts_total"], 1)
    st.progress(data["concepts_mastered"] / total, text=f"{data['concepts_mastered']}/{data['concepts_total']}")

    st.markdown("**Total XP**")
    st.metric("XP", data["total_xp"])
