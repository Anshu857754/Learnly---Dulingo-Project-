import streamlit as st

from lib.analytics import set_person_properties, track
from lib.api_client import ApiError, api_request, set_token


def render_landing() -> None:
    st.markdown("<h1 style='text-align:center;'>🧠 Learnly</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align:center;color:#666;'>Learn AI engineering concepts the Duolingo way — "
        "adaptive lessons, AI-graded answers, and grounded explanations.</p>",
        unsafe_allow_html=True,
    )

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
