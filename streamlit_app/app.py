import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from lib.analytics import init_analytics  # noqa: E402
from lib.api_client import ApiError, api_request, clear_token  # noqa: E402
from lib.session import init_session_state  # noqa: E402
from views.landing import render_landing  # noqa: E402
from views.leaderboard import render_leaderboard  # noqa: E402
from views.lesson import render_lesson  # noqa: E402
from views.lesson_complete import render_lesson_complete  # noqa: E402
from views.nav import render_top_nav  # noqa: E402
from views.profile import render_profile  # noqa: E402
from views.skill_tree import render_skill_tree  # noqa: E402

st.set_page_config(page_title="Learnly — AI Concepts Learner", page_icon="🧠", layout="centered")

init_session_state()
init_analytics()


def _is_authenticated() -> bool:
    """A token with no matching user object can happen after a Streamlit
    server hot-reload preserves a session's token but drops other state, or
    any other partial-session edge case. Rather than let every view assume
    `st.session_state["user"]` is always populated whenever a token exists,
    resolve that inconsistency once, here, before any view renders."""
    if not st.session_state["token"]:
        return False
    if st.session_state["user"] is not None:
        return True
    try:
        st.session_state["user"] = api_request("/api/auth/me")
        return True
    except ApiError:
        clear_token()
        return False


if not _is_authenticated():
    render_landing()
else:
    view = st.session_state["view"]

    # The lesson flow renders its own minimal chrome (exit button + progress
    # bar) instead of the full nav, matching Duolingo's focused lesson screen.
    if view not in ("lesson", "lesson_complete"):
        render_top_nav()

    if view == "learn":
        render_skill_tree()
    elif view == "lesson":
        render_lesson()
    elif view == "lesson_complete":
        render_lesson_complete()
    elif view == "profile":
        render_profile()
    elif view == "leaderboard":
        render_leaderboard()
    else:
        st.session_state["view"] = "learn"
        st.rerun()
