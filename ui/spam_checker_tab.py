"""Standalone Spam Checker view for MailCraft AI."""

import streamlit as st

from src.spam_detector import analyze_spam_risk
from ui.styles import get_risk_badge_class


def render_spam_checker() -> None:
    """Allow users to paste an existing subject and body for spam-risk analysis."""
    st.subheader("Spam Checker")
    st.caption(
        "Paste any email subject and body to scan for common spam trigger words, "
        "formatting risks, and safer alternatives."
    )

    with st.form("spam_checker_form"):
        subject_input = st.text_input(
            "Email Subject",
            placeholder="e.g., URGENT: Act now for a 100% free deal!",
        )
        body_input = st.text_area(
            "Email Body",
            height=180,
            placeholder="Paste your email body here...",
        )
        submitted = st.form_submit_button("Analyze Spam Risk", type="primary", use_container_width=True)

    if submitted:
        if not subject_input.strip() and not body_input.strip():
            st.warning("Please enter a subject line or email body before analyzing.")
        else:
            st.session_state["spam_check_result"] = analyze_spam_risk(
                subject=subject_input,
                body=body_input,
            )

    result = st.session_state.get("spam_check_result")
    if not result:
        return

    st.markdown("---")
    badge_cls = get_risk_badge_class(result["risk_level"])
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Spam-Risk Score", f"{result['score']} / 100")
    with col2:
        st.markdown(
            f"**Risk Classification:** <span class='badge {badge_cls}'>{result['risk_level']} Risk</span>",
            unsafe_allow_html=True,
        )
        st.caption(result["disclaimer"])

    if result["matched_terms"]:
        st.markdown("#### Detected Trigger Terms")
        st.dataframe(result["matched_terms"], use_container_width=True, hide_index=True)
    else:
        st.success("No trigger words from the spam dataset were detected.")

    if result["suggestions"]:
        st.markdown("#### Safer Alternatives & Recommendations")
        for suggestion in result["suggestions"]:
            st.write(f"- {suggestion}")
