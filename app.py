"""Main Streamlit entry point for MailCraft AI (Project ID: AI-CM-003)."""

import streamlit as st

from src.config import APP_VERSION, PROJECT_ID
from ui.ab_testing_tab import render_ab_testing
from ui.analytics_tab import render_analytics
from ui.dashboard_tab import render_dashboard
from ui.generator_tab import render_email_generator
from ui.history_tab import render_history
from ui.sequence_tab import render_sequences
from ui.spam_checker_tab import render_spam_checker
from ui.styles import inject_custom_css

PAGES = {
    "Dashboard": render_dashboard,
    "Email Generator": render_email_generator,
    "A/B Testing": render_ab_testing,
    "Multi-Email Sequences": render_sequences,
    "Spam Checker": render_spam_checker,
    "Campaign Analytics": render_analytics,
    "History": render_history,
}


def main() -> None:
    """Configure page layout, sidebar navigation, and active view."""
    st.set_page_config(
        page_title="MailCraft AI — Intelligent Email Marketing Assistant",
        page_icon="✉️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_css()

    with st.sidebar:
        st.markdown("## ✉️ MailCraft AI")
        st.caption(f"Intelligent Email Marketing Assistant\nProject `{PROJECT_ID}` • v{APP_VERSION}")
        st.markdown("---")
        selected_page = st.radio(
            "Navigation",
            options=list(PAGES.keys()),
            key="nav_page",
        )
        st.markdown("---")
        st.info(
            "**Engine:** Template-based NLP (NLTK + JSON)\n\n"
            "**Safety:** Offline drafting only — no real emails are sent."
        )

    st.markdown(
        """
        <div class="main-header">
            <h1 class="main-title">MailCraft AI</h1>
            <p class="main-subtitle">Intelligent Email Marketing Assistant • Template-based NLP Engine</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_fn = PAGES[selected_page]
    render_fn()


if __name__ == "__main__":
    main()
