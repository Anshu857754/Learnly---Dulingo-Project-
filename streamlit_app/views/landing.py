import streamlit as st

from lib.analytics import set_person_properties, track
from lib.api_client import ApiError, api_request, health_check, set_token

_PILL = (
    "<div style='text-align:center;margin-bottom:1rem;'>"
    "<span style='display:inline-block;padding:0.2rem 0.7rem;border-radius:999px;"
    "font-size:0.78rem;background:{bg};color:{fg};'>{label}</span></div>"
)


@st.fragment(run_every="5s")
def _render_backend_status() -> None:
    """Live backend badge, polled on its own fragment clock.

    The backend sleeps on Render's free tier and takes ~30-60s to wake, during
    which a login just hangs with nothing on screen. Polling here both tells
    the user what's happening and wakes the service, so by the time the badge
    turns green a login will actually go through.
    """
    reachable, seconds = health_check()
    if reachable and seconds is not None and seconds < 2.0:
        style = {"bg": "#e7f7ec", "fg": "#136c34", "label": f"🟢 Backend live · {seconds * 1000:.0f} ms"}
    elif reachable:
        style = {"bg": "#fdf3e2", "fg": "#8a5a00", "label": f"🟡 Backend warming up · {seconds:.1f}s"}
    else:
        style = {"bg": "#fdf3e2", "fg": "#8a5a00", "label": "🟡 Backend waking up — this can take up to a minute"}
    st.markdown(_PILL.format(**style), unsafe_allow_html=True)


def render_landing() -> None:
    st.markdown("<h1 style='text-align:center;'>🧠 Learnly</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align:center;color:#666;'>Learn AI engineering concepts the Duolingo way — "
        "adaptive lessons, AI-graded answers, and grounded explanations.</p>",
        unsafe_allow_html=True,
    )

    _render_backend_status()

    tab_signup, tab_login = st.tabs(["Sign up", "Log in"])

    with tab_signup:
        with st.form("signup_form"):
            display_name = st.text_input("Display name")
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password (min 8 characters)", type="password", key="signup_password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            try:
                data = api_request(
                    "/api/auth/register",
                    method="POST",
                    json={"email": email, "password": password, "display_name": display_name},
                    auth=False,
                )
                _complete_login(data["access_token"], data["user"])
                track(data["user"]["id"], "user_signed_up", {"signup_method": "email"})
                st.rerun()
            except ApiError as exc:
                st.error(exc.message)

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Log in", use_container_width=True)
        if submitted:
            try:
                data = api_request("/api/auth/login", method="POST", json={"email": email, "password": password}, auth=False)
                set_token(data["access_token"])
                user = api_request("/api/auth/me")
                _complete_login(data["access_token"], user)
                track(user["id"], "user_logged_in", {"method": "email"})
                st.rerun()
            except ApiError as exc:
                st.error(exc.message)

    st.caption("Demo account: demo@example.com / Demo1234!")


def _complete_login(token: str, user: dict) -> None:
    set_token(token)
    st.session_state["user"] = user
    st.session_state["view"] = "learn"
    set_person_properties(
        user["id"],
        {
            "total_xp": user["total_xp"],
            "current_streak": user["current_streak"],
            "longest_streak": user["longest_streak"],
        },
    )
