import time

import streamlit as st

from lib.analytics import set_person_properties, track
from lib.api_client import ApiError, api_request, health_check, set_token
from lib.copy import t
from views.language import render_language_radio

DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "Demo1234!"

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


def _language_picker() -> None:
    """Offered before login, not just after: someone who reads more comfortably
    in Hinglish should be able to switch before they've typed anything, rather
    than discovering the option once they're already inside."""
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        render_language_radio(horizontal=True, label_visibility="collapsed")


def _apply_demo_prefill() -> None:
    """Seed the login fields with the demo account.

    Has to happen before the form's widgets are instantiated -- Streamlit only
    lets you set a widget's value through session_state ahead of time, and
    raises if you assign to its key after it has been created this run. So the
    button just raises a flag and reruns; the fill happens here, at the top.
    """
    if st.session_state.pop("_prefill_demo", False):
        st.session_state["login_email"] = DEMO_EMAIL
        st.session_state["login_password"] = DEMO_PASSWORD
        st.toast(t("demo_filled"))


def render_landing() -> None:
    _apply_demo_prefill()

    st.markdown("<h1 style='text-align:center;'>🧠 Learnly</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p style='text-align:center;color:#666;'>Learn AI engineering concepts the Duolingo way — "
        "adaptive lessons, AI-graded answers, and grounded explanations.</p>",
        unsafe_allow_html=True,
    )

    _render_backend_status()
    _language_picker()

    tab_signup, tab_login = st.tabs(["Sign up", "Log in"])

    with tab_signup:
        with st.form("signup_form"):
            display_name = st.text_input("Display name")
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password (min 8 characters)", type="password", key="signup_password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            _run_signup(display_name.strip(), email.strip(), password)

    with tab_login:
        # Outside the form on purpose: Streamlit only allows submit buttons
        # inside one, and a form wouldn't fire this until submit anyway.
        if st.button(t("use_demo"), use_container_width=True, help=t("use_demo_help")):
            st.session_state["_prefill_demo"] = True
            st.rerun()

        with st.form("login_form"):
            email = st.text_input("Email", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            submitted = st.form_submit_button("Log in", use_container_width=True)
        if submitted:
            _run_login(email.strip(), password)

    st.caption(f"Demo account: {DEMO_EMAIL} / {DEMO_PASSWORD}")


def _run_login(email: str, password: str) -> None:
    # Blank fields are caught here rather than by the API: the backend is on a
    # free tier that can take a minute to wake, so a request we already know
    # will fail is the most expensive possible way to tell someone they forgot
    # to type their password.
    if not email:
        st.error(t("need_email"))
        return
    if not password:
        st.error(t("need_password"))
        return

    reachable, _ = health_check(timeout=1.5)
    with st.status(t("signing_in"), expanded=True) as status:
        if not reachable:
            st.write(f"⏳ {t('waking_backend')}")
        st.write(f"🔑 {t('checking_credentials')}")
        try:
            data = api_request("/api/auth/login", method="POST", json={"email": email, "password": password}, auth=False)
            set_token(data["access_token"])
            st.write(f"👤 {t('loading_profile')}")
            user = api_request("/api/auth/me")
        except ApiError as exc:
            status.update(label=exc.message, state="error", expanded=False)
            st.error(exc.message)
            return

        _complete_login(data["access_token"], user)
        track(user["id"], "user_logged_in", {"method": "email"})
        status.update(label=t("welcome_back", name=user.get("display_name") or "learner"), state="complete")

    # A beat so the success state is actually readable -- without it the rerun
    # wipes the status box in the same frame it turns green.
    time.sleep(0.6)
    st.rerun()


def _run_signup(display_name: str, email: str, password: str) -> None:
    if not display_name:
        st.error(t("need_name"))
        return
    if not email:
        st.error(t("need_email"))
        return
    if len(password) < 8:
        st.error(t("password_too_short") if password else t("need_password"))
        return

    reachable, _ = health_check(timeout=1.5)
    with st.status(t("creating_account"), expanded=True) as status:
        if not reachable:
            st.write(f"⏳ {t('waking_backend')}")
        try:
            data = api_request(
                "/api/auth/register",
                method="POST",
                json={"email": email, "password": password, "display_name": display_name},
                auth=False,
            )
        except ApiError as exc:
            status.update(label=exc.message, state="error", expanded=False)
            st.error(exc.message)
            return

        st.write(f"🌱 {t('building_tree')}")
        _complete_login(data["access_token"], data["user"])
        track(data["user"]["id"], "user_signed_up", {"signup_method": "email"})
        status.update(label=t("account_ready", name=display_name), state="complete")

    time.sleep(0.6)
    st.rerun()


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
