"""Thin requests-based client for the FastAPI backend.

Since Streamlit runs entirely server-side, this call happens server-to-server
(Streamlit's Python process -> FastAPI), not from a browser -- there is no
CORS concern here at all, unlike a React SPA calling the API from the
client's browser. The auth token lives in `st.session_state`, which is
per-browser-session state held in the Streamlit server process.
"""

from __future__ import annotations

import os

import requests
import streamlit as st

import time
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

def _setting(name: str, default: str) -> str:
    """Read config from st.secrets first, then the environment.

    Streamlit Community Cloud supplies config via secrets, not env vars, so
    secrets take precedence; locally `.env`/the shell environment still works.
    """
    try:
        value = st.secrets[name]
    except Exception:
        value = None
    return str(value) if value else os.environ.get(name, default)


API_BASE_URL = _setting("API_BASE_URL", "http://localhost:8000").rstrip("/")
MAX_RETRIES = int(_setting("API_MAX_RETRIES", "3"))


def _get_session() -> requests.Session:
    session = requests.Session()
    retry_strategy = Retry(
        total=MAX_RETRIES,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


class ApiError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def get_token() -> str | None:
    return st.session_state.get("token")


def set_token(token: str) -> None:
    st.session_state["token"] = token


def clear_token() -> None:
    st.session_state["token"] = None
    st.session_state["user"] = None


def _extract_message(body, fallback: str) -> str:
    if not isinstance(body, dict):
        return fallback
    detail = body.get("detail")
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list) and detail:
        return ", ".join(str(d.get("msg", d)) for d in detail)
    return fallback


def api_request(
    path: str,
    method: str = "GET",
    json: dict | None = None,
    params: dict | None = None,
    auth: bool = True,
):
    url = f"{API_BASE_URL}{path}"
    headers = {}
    if auth:
        token = get_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"

    session = _get_session()
    resp = None
    last_exc = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = session.request(method, url, json=json, params=params, headers=headers, timeout=30)
            break
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < MAX_RETRIES:
                time.sleep(0.5 * attempt)

    if resp is None:
        raise ApiError(0, f"Could not reach the API at {API_BASE_URL} after {MAX_RETRIES} retries: {last_exc}") from last_exc

    if resp.status_code == 401:
        clear_token()
        raise ApiError(401, "Session expired. Please log in again.")

    if not resp.ok:
        try:
            body = resp.json()
        except ValueError:
            body = None
        raise ApiError(resp.status_code, _extract_message(body, f"Request failed ({resp.status_code})"))

    if resp.status_code == 204 or not resp.content:
        return None
    return resp.json()

