"""PostHog analytics -- server-side capture via the Python SDK.

This is the one place the Streamlit rewrite genuinely differs from a
browser-based SPA: there is no posthog-js running in a browser, so every
event is captured from the server with the logged-in user's id as the
`distinct_id`. This is arguably more reliable than client-side capture (no
ad-blockers, no missed events from a closed tab) at the cost of losing
automatic browser/session metadata that posthog-js would otherwise attach.
"""

from __future__ import annotations

import os

import posthog

_initialized = False


def init_analytics() -> None:
    global _initialized
    if _initialized:
        return
    key = os.environ.get("POSTHOG_API_KEY")
    if not key:
        return  # no-op mode, e.g. local dev without a PostHog project
    posthog.api_key = key
    posthog.host = os.environ.get("POSTHOG_HOST", "https://us.i.posthog.com")
    _initialized = True


def track(user_id: str | None, event: str, props: dict | None = None) -> None:
    if not _initialized or not user_id:
        return
    try:
        posthog.capture(user_id, event, props or {})
    except Exception:
        pass  # analytics must never break the app


def set_person_properties(user_id: str | None, props: dict) -> None:
    if not _initialized or not user_id:
        return
    try:
        posthog.capture(user_id, "$set", {"$set": props})
    except Exception:
        pass
