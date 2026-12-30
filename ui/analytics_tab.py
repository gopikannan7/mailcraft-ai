"""Campaign Analytics view powered by Pandas and heuristic scoring."""

import streamlit as st

from src.analytics import analyze_campaigns, compare_ab_variants_analytics
from src.storage import load_history


def render_analytics() -> None:
    """Display aggregate metrics, distributions, and A/B heuristic comparison."""
    st.subheader("Campaign Analytics")
    st.caption(
        "Aggregate drafting metrics computed from saved history using Pandas. "
        "All scores are heuristic estimates; real-world open and click rates are not fabricated."
    )

    history = load_history()
    summary = analyze_campaigns(history)
    st.info(summary["note"])

    if summary["total_emails"] == 0:
        st.warning("No saved campaigns found yet. Generate and save emails to unlock analytics.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Emails Analyzed", summary["total_emails"])
        c2.metric("Avg Subject Length", f"{summary['avg_subject_length']} chars")
        c3.metric("Avg Body Length", f"{summary['avg_body_word_count']} words")
        c4.metric(
            "Avg Heuristic Engagement",
            f"{summary['engagement_summary']['average_score']} / 100",
        )

        left, right = st.columns(2)
        with left:
            st.markdown("#### Spam-Risk Distribution")
            st.bar_chart(summary["spam_risk_counts"])
            st.markdown("#### Campaign-Type Breakdown")
            st.bar_chart(summary["campaign_type_counts"])
        with right:
            st.markdown("#### Tone Breakdown")
            st.bar_chart(summary["tone_counts"])
            st.markdown("#### Engagement Rating Counts")
            rating_counts = summary["engagement_summary"]["rating_counts"]
            if rating_counts:
                st.bar_chart(rating_counts)

        st.markdown("#### Improvement Suggestions")
        for tip in summary["improvement_suggestions"]:
            st.write(f"- {tip}")

    # Show A/B comparison if an A/B test was generated in the current session
    ab_result = st.session_state.get("ab_test_result")
    if ab_result:
        st.markdown("---")
        st.markdown("#### Latest Session A/B Comparison")
        ab_comp = compare_ab_variants_analytics(ab_result)
        st.dataframe(ab_comp["variants"], use_container_width=True)
        st.caption(ab_comp["note"])
