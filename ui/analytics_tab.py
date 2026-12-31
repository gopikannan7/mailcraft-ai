"""Advanced Campaign Analytics Centre with filters and CSV/JSON export."""

import streamlit as st

from src.analytics import (
    analyze_campaigns,
    build_campaigns_dataframe,
    compare_ab_variants_analytics,
)
from src.auth import get_user_history_file
from src.config import AUDIENCE_TYPES, CAMPAIGN_TYPES, SUPPORTED_TONES
from src.storage import load_history
from ui.styles import format_json_download


def render_analytics() -> None:
    """Display filtered aggregate metrics, distributions, A/B comparison, and exports."""
    user = st.session_state.get("current_user") or {}
    history = load_history(get_user_history_file(user.get("user_id")))

    st.subheader("Campaign Analytics Centre")
    st.caption(
        "Filterable drafting metrics powered by Pandas. "
        "All engagement values are heuristic estimates; real-world open/click rates are not fabricated."
    )

    f1, f2, f3 = st.columns(3)
    ctype_filter = f1.selectbox("Campaign Type", options=["All"] + list(CAMPAIGN_TYPES))
    tone_filter = f2.selectbox("Tone", options=["All"] + list(SUPPORTED_TONES))
    aud_filter = f3.selectbox("Audience", options=["All"] + list(AUDIENCE_TYPES))

    filtered = [
        h for h in history
        if (ctype_filter == "All" or h.get("campaign_type") == ctype_filter)
        and (tone_filter == "All" or h.get("tone") == tone_filter)
        and (aud_filter == "All" or h.get("audience_type") == aud_filter)
    ]

    summary = analyze_campaigns(filtered)
    df = build_campaigns_dataframe(filtered)
    st.info(summary["note"])

    if summary["total_emails"] == 0:
        st.warning("No matching saved campaigns found. Adjust filters or generate and save emails.")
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

        e1, e2 = st.columns(2)
        e1.download_button(
            "Export Report (.csv)",
            data=df.to_csv(index=False),
            file_name="mailcraft_analytics.csv",
            mime="text/csv",
            width="stretch",
        )
        e2.download_button(
            "Export Report (.json)",
            data=format_json_download(summary),
            file_name="mailcraft_analytics.json",
            mime="application/json",
            width="stretch",
        )

    ab_result = st.session_state.get("ab_test_result")
    if ab_result:
        st.markdown("---")
        st.markdown("#### Latest Session A/B Comparison")
        ab_comp = compare_ab_variants_analytics(ab_result)
        st.dataframe(ab_comp["variants"], width="stretch")
        st.caption(ab_comp["note"])
