"""Dashboard view for MailCraft AI displaying KPIs and recent history."""

import streamlit as st

from src.analytics import analyze_campaigns, build_campaigns_dataframe
from src.storage import load_history


def render_dashboard() -> None:
    """Render overview metrics, spam distribution, and recent campaign history."""
    st.subheader("Workspace Dashboard")
    st.caption(
        "Overview of your template-based NLP email generations. "
        "Engagement and spam figures are heuristic drafting estimates, not live campaign metrics."
    )

    history = load_history()
    summary = analyze_campaigns(history)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Generated Emails", summary["total_emails"])
    col2.metric("Campaign Types Used", len(summary["campaign_type_counts"]))
    col3.metric("Avg Heuristic Engagement", f"{summary['engagement_summary']['average_score']} / 100")
    col4.metric("Low-Risk Emails", summary["spam_risk_counts"].get("Low", 0))

    if summary["total_emails"] == 0:
        st.info(
            "No emails saved in history yet. Use the **Email Generator**, **A/B Testing**, "
            "or **Multi-Email Sequences** pages to generate and save your first campaign."
        )
        return

    left_col, right_col = st.columns(2)
    with left_col:
        st.markdown("#### Campaign Types")
        st.bar_chart(summary["campaign_type_counts"])

    with right_col:
        st.markdown("#### Spam-Risk Distribution")
        st.bar_chart(summary["spam_risk_counts"])

    st.markdown("#### Recent Campaign History")
    recent_rows = list(reversed(history[-10:]))
    recent_df = build_campaigns_dataframe(recent_rows)
    if not recent_df.empty:
        display_df = recent_df[
            ["campaign_type", "tone", "subject_length", "body_word_count", "spam_risk_level", "engagement_score"]
        ]
        st.dataframe(display_df, use_container_width=True, hide_index=True)
