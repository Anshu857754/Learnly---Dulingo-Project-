"""The language picker, shared by the landing page, the top nav and the lesson.

All three render the *same* widget key. That matters: with a key each, the
picker you weren't looking at kept its old selection, and the next time it
rendered Streamlit preferred that stale widget state over the `index` argument
and immediately flipped the language back. One key, reseeded from
`st.session_state["language"]` on every render, keeps the source of truth in
one place. The three never appear in the same run, so they can't collide.

`language` itself is deliberately NOT the widget key. Streamlit discards the
state of widgets that aren't rendered, and no picker renders on the
lesson-complete screen -- binding directly would silently reset a learner's
choice to English every time they finished a lesson.
"""

import streamlit as st

from lib.copy import t

LANGUAGE_OPTIONS = {"en": "🇬🇧  English", "hinglish": "🇮🇳  Hinglish"}

_WIDGET_KEY = "_language_picker"


def _apply(choice: str) -> None:
    if choice != st.session_state.get("language", "en"):
        st.session_state["language"] = choice
        st.rerun()


def render_language_radio(*, horizontal: bool = False, label_visibility: str = "visible") -> None:
    current = st.session_state.get("language", "en")
    # Seed the widget from the source of truth before it's instantiated, so a
    # change made from a different picker is reflected here.
    st.session_state[_WIDGET_KEY] = current

    choice = st.radio(
        t("language_label"),
        list(LANGUAGE_OPTIONS),
        format_func=lambda key: LANGUAGE_OPTIONS[key],
        horizontal=horizontal,
        label_visibility=label_visibility,
        key=_WIDGET_KEY,
    )
    _apply(choice)


def render_language_popover() -> None:
    """Compact form for the nav and the lesson header, where space is tight."""
    current = st.session_state.get("language", "en")
    with st.popover(LANGUAGE_OPTIONS[current], use_container_width=True):
        render_language_radio()
        st.caption(t("any_language_hint"))
