"""Main Streamlit entry point for MailCraft AI (Project ID: AI-CM-003)."""

import streamlit as st

from src.auth import get_user_initials
from src.config import APP_VERSION, PROJECT_ID
from ui.ab_testing_tab import render_ab_testing
from ui.ai_assistant_tab import render_ai_assistant
from ui.analytics_tab import render_analytics
from ui.automation_tab import render_automation
from ui.campaign_tab import render_campaigns
from ui.composer_tab import render_composer
from ui.dashboard_tab import render_dashboard
from ui.generator_tab import render_email_generator
from ui.history_tab import render_history
from ui.inbox_tab import render_smart_mail_workspace
from ui.landing_page import render_landing_page
from ui.login_page import render_login_page, render_profile_page
from ui.sequence_tab import render_sequences
from ui.settings_tab import render_settings
from ui.spam_checker_tab import render_spam_checker
from ui.styles import inject_custom_css, render_brand_header
from ui.theme import ACCENT_PALETTES, get_brand_logo_img, get_theme_tokens

PAGES = {
    "Dashboard": render_dashboard,
    "Smart Mail Workspace": render_smart_mail_workspace,
    "AI Assistant": render_ai_assistant,
    "Email Composer": render_composer,
    "Campaigns": render_campaigns,
    "Email Generator": render_email_generator,
    "A/B Testing": render_ab_testing,
    "Multi-Email Sequences": render_sequences,
    "Spam Checker": render_spam_checker,
    "Campaign Analytics": render_analytics,
    "Automation": render_automation,
    "History": render_history,
    "Settings": render_settings,
    "Profile": render_profile_page,
}


def _init_session_state() -> None:
    """Ensure theme, navigation, and authentication state keys exist and are valid."""
    st.session_state.setdefault("theme_mode", "Light")
    st.session_state.setdefault("accent_color", "Indigo")
    st.session_state.setdefault("compact_layout", False)
    st.session_state.setdefault("auth_view", "landing")
    st.session_state.setdefault("current_user", None)
    if st.session_state.get("nav_page") not in PAGES:
        st.session_state["nav_page"] = "Dashboard"


def main() -> None:
    """Configure page layout, auth routing, sidebar navigation, and active view."""
    st.set_page_config(
        page_title="MailCraft AI — Intelligent Email Marketing Assistant",
        page_icon="✉️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _init_session_state()
    inject_custom_css()

    tokens = get_theme_tokens(
        st.session_state["theme_mode"],
        st.session_state["accent_color"],
    )

    user = st.session_state.get("current_user")
    auth_view = st.session_state.get("auth_view", "landing")

    with st.sidebar:
        st.html(
            f'<div style="display:flex;align-items:center;gap:0.65rem;margin-bottom:0.25rem;">'
            f'{get_brand_logo_img(size=30, accent_color=tokens["accent"])}'
            f'<span style="font-size:1.2rem;font-weight:700;">MailCraft AI</span></div>'
        )
        st.caption(f"Intelligent Email Marketing Assistant\nProject `{PROJECT_ID}` • v{APP_VERSION}")
        st.markdown("---")

        if user and auth_view == "workspace":
            initials = get_user_initials(user.get("full_name", "MC"))
            role_tag = "Demo" if user.get("is_demo") else "Account"
            st.html(
                f'<div style="display:flex;align-items:center;gap:0.6rem;padding:0.4rem 0 0.6rem 0;">'
                f'<div style="width:32px;height:32px;border-radius:999px;background:{tokens["accent"]};'
                f'color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.8rem;">'
                f"{initials}</div>"
                f'<div style="line-height:1.2;"><div style="font-weight:600;font-size:0.88rem;">{user.get("full_name", "")}</div>'
                f'<div style="font-size:0.75rem;opacity:0.75;">{role_tag} • {user.get("organization", "")}</div></div>'
                f"</div>"
            )
            selected_page = st.radio(
                "Navigation",
                options=list(PAGES.keys()),
                key="nav_page",
            )
            if st.button("Logout", width="stretch"):
                st.session_state["current_user"] = None
                st.session_state["auth_view"] = "landing"
                st.rerun()
        else:
            st.write("Welcome to MailCraft AI.")
            if st.button("Welcome Page", width="stretch"):
                st.session_state["auth_view"] = "landing"
                st.rerun()
            if st.button("Sign In / Register", width="stretch"):
                st.session_state["auth_view"] = "login"
                st.rerun()

        st.markdown("---")
        with st.expander("Appearance", expanded=False):
            st.radio("Theme", options=("Light", "Dark"), key="theme_mode", horizontal=True)
            st.selectbox("Accent Color", options=list(ACCENT_PALETTES.keys()), key="accent_color")
            st.checkbox("Compact Cards", key="compact_layout")

        st.info(
            "**Engine:** Template-based NLP (NLTK + JSON)\n\n"
            "**Safety:** Offline drafting only — no real emails are sent."
        )

    # Route between Landing Page, Login/Register, and Authenticated Workspace
    if not user or auth_view == "landing":
        if auth_view == "login":
            render_login_page()
        else:
            render_landing_page()
        return

    if auth_view == "login":
        render_login_page()
        return

    render_brand_header()
    PAGES[selected_page]()


if __name__ == "__main__":
    main()
