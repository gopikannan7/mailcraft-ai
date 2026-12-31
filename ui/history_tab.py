"""Campaign History view with inspection and safe two-step clearing."""

import streamlit as st

from src.auth import get_user_history_file
from src.storage import clear_history, load_history


def render_history() -> None:
    """Display saved campaign history, inspect details, and clear with confirmation."""
    user = st.session_state.get("current_user") or {}
    history_file = get_user_history_file(user.get("user_id"))

    st.subheader("Generation History")
    st.caption("View previously generated emails stored locally for your workspace.")

    history = load_history(history_file)

    if not history:
        st.info("History is currently empty.")
        return

    st.write(f"Showing **{len(history)}** saved generation(s) (newest first).")

    for idx, entry in enumerate(reversed(history)):
        entry_id = entry.get("id", f"entry-{idx}")
        title = (
            f"[{entry.get('campaign_type', 'Campaign')} | {entry.get('tone', 'Tone')}] "
            f"{entry.get('subject', 'Untitled')} — "
            f"Engagement: {entry.get('engagement_score', 'N/A')}/100, "
            f"Spam: {entry.get('spam_risk_level', 'N/A')}"
        )
        with st.expander(title):
            st.markdown(f"**ID:** `{entry_id}` | **Created:** `{entry.get('created_at', 'N/A')}`")
            st.markdown(f"**Product:** {entry.get('product_name', 'N/A')} | **Audience:** {entry.get('audience_type', 'N/A')}")
            st.markdown(f"**Subject:** {entry.get('subject', '')}")
            st.text_area(
                "Body",
                value=entry.get("body", ""),
                height=140,
                disabled=True,
                key=f"hist_body_{entry_id}_{idx}",
            )
            st.markdown(f"**CTA:** {entry.get('cta', 'N/A')}")

    st.markdown("---")
    st.markdown("#### Danger Zone")
    confirm_clear = st.checkbox("I confirm I want to permanently clear all saved history.")
    if st.button("Clear All History", disabled=not confirm_clear):
        clear_history(history_file)
        st.success("All saved campaign history has been cleared.")
        st.rerun()
