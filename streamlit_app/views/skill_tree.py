import streamlit as st

from lib.analytics import track
from lib.api_client import ApiError, api_request
from lib.session import start_lesson

# Four visually distinct states -- the concrete UI proof-point for the
# adaptive-mastery/SRS differentiator. "review" (due for review) is
# deliberately styled differently from a fresh "mastered" concept even though
# both are technically "known", since one is decaying and needs a refresher.
STATUS_STYLE = {
    "locked": {"bg": "#e2e8f0", "border": "#cbd5e1", "icon": "🔒", "label": "#94a3b8"},
    "available": {"bg": "#ffffff", "border": "#2e90fa", "icon": "🟦", "label": "#1857b5"},
    "learning": {"bg": "#eaf4ff", "border": "#2e90fa", "icon": "📘", "label": "#1857b5"},
    "review": {"bg": "#fff7e6", "border": "#f79009", "icon": "⏰", "label": "#b54708"},
    "mastered": {"bg": "#eafbf1", "border": "#1cb672", "icon": "⭐", "label": "#12764c"},
}


def render_skill_tree() -> None:
    try:
        data = api_request("/api/skill-tree")
    except ApiError as exc:
        st.error(exc.message)
        return

    all_concepts = [c for unit in data["units"] for c in unit["concepts"]]
    mastered_count = sum(1 for c in all_concepts if c["status"] == "mastered")
    due_count = sum(1 for c in all_concepts if c["status"] == "review")

    if not st.session_state.get("_skilltree_tracked"):
        st.session_state["_skilltree_tracked"] = True
        track(
            st.session_state["user"]["id"],
            "skill_tree_viewed",
            {"concepts_mastered_count": mastered_count, "concepts_due_count": due_count},
        )

    if st.button("▶️  Continue", type="primary", use_container_width=True):
        try:
            next_data = api_request("/api/next")
        except ApiError as exc:
            st.error(exc.message)
        else:
            track(
                st.session_state["user"]["id"],
                "what_next_requested",
                {
                    "returned_concept_id": next_data["concept"]["id"] if next_data["concept"] else None,
                    "reason": next_data["reason"],
                },
            )
            if next_data["concept"]:
                start_lesson(next_data["concept"]["id"], next_data["concept"]["title"])
                st.rerun()
            else:
                st.success("You're all caught up! 🎉 Check back later for reviews.")

    for unit_index, unit in enumerate(data["units"]):
        mastered_in_unit = sum(1 for c in unit["concepts"] if c["status"] == "mastered")
        with st.container(border=True):
            st.markdown(f"**Unit {unit_index + 1} — {unit['title']}**")
            st.caption(f"{mastered_in_unit}/{len(unit['concepts'])} mastered")

            cols = st.columns(len(unit["concepts"]))
            for col, concept in zip(cols, unit["concepts"]):
                style = STATUS_STYLE[concept["status"]]
                with col:
                    st.markdown(
                        f"""<div style="border:3px solid {style['border']};background:{style['bg']};
                        border-radius:16px;padding:10px 4px;text-align:center;margin-bottom:6px;min-height:80px;">
                        <div style="font-size:26px;">{style['icon']}</div>
                        <div style="font-weight:700;font-size:11px;color:{style['label']};line-height:1.2;">{concept['title']}</div>
                        </div>""",
                        unsafe_allow_html=True,
                    )
                    is_locked = concept["status"] == "locked"
                    button_label = "🔒" if is_locked else "Practice"
                    if st.button(button_label, key=f"practice_{concept['id']}", disabled=is_locked, use_container_width=True):
                        start_lesson(concept["id"], concept["title"])
                        st.rerun()
