import streamlit as st

from lib.analytics import track
from lib.api_client import ApiError, api_request

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def render_leaderboard() -> None:
    scope = st.radio(
        "Scope",
        ["alltime", "weekly"],
        horizontal=True,
        format_func=lambda s: "All time" if s == "alltime" else "This week",
        label_visibility="collapsed",
    )

    try:
        entries = api_request("/api/leaderboard", params={"scope": scope})
    except ApiError as exc:
        st.error(exc.message)
        return

    my_name = st.session_state["user"]["display_name"]
    my_entry = next((e for e in entries if e["display_name"] == my_name), None)
    track(
        st.session_state["user"]["id"],
        "leaderboard_viewed",
        {"rank": my_entry["rank"] if my_entry else None, "total_participants": len(entries)},
    )

    if not entries:
        st.caption("No entries yet.")
        return

    for entry in entries:
        is_me = entry["display_name"] == my_name
        with st.container(border=is_me):
            cols = st.columns([1, 5, 2])
            cols[0].markdown(MEDALS.get(entry["rank"], f"#{entry['rank']}"))
            cols[1].markdown(f"**{entry['display_name']}**" + (" (you)" if is_me else ""))
            cols[2].markdown(f"**{entry['xp']} XP**")
