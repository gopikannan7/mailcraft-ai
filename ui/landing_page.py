"""Welcome / Landing Page for MailCraft AI."""

import streamlit as st

from src.auth import create_demo_user
from src.config import APP_VERSION, PROJECT_ID
from ui.styles import get_active_theme
from ui.theme import get_brand_logo_img


def render_landing_page() -> None:
    """Render the formal MailCraft AI opening experience before entering the workspace."""
    tokens = get_active_theme()
    logo_img = get_brand_logo_img(size=54, accent_color=tokens["accent"])

    # Hero Section
    st.html(
        f'<div class="mc-card" style="padding:2.25rem 2rem;text-align:center;">'
        f'<div style="display:flex;justify-content:center;margin-bottom:1rem;">{logo_img}</div>'
        f'<h1 style="font-size:2.2rem;font-weight:800;margin:0 0 0.5rem 0;">MailCraft AI</h1>'
        f'<p style="font-size:1.15rem;font-weight:600;color:{tokens["accent"]};margin:0 0 0.85rem 0;">'
        f"Smarter Emails. Better Connections. Intelligent Campaigns.</p>"
        f'<p style="max-width:700px;margin:0 auto;font-size:0.98rem;color:{tokens["text_muted"]};line-height:1.6;">'
        f"A modular email marketing and local mail management SaaS platform. "
        f"Runs offline by default using template-based NLP and NLTK, with optional external LLM configuration "
        f"(no Gmail sync or automated email sending)."
        f"</p>"
        f"</div>"
    )

    # Primary CTA Buttons
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("Get Started (Create Account)", type="primary", width="stretch"):
            st.session_state["auth_view"] = "login"
            st.session_state["auth_mode"] = "Register"
            st.rerun()
    with b2:
        if st.button("Login to Workspace", width="stretch"):
            st.session_state["auth_view"] = "login"
            st.session_state["auth_mode"] = "Login"
            st.rerun()
    with b3:
        if st.button("Try Demo Workspace", width="stretch"):
            st.session_state["current_user"] = create_demo_user()
            st.session_state["auth_view"] = "workspace"
            st.rerun()

    st.markdown("### Platform Highlights (v2.0)")
    c1, c2, c3, c4 = st.columns(4)
    highlights = [
        (
            "Smart Mail Workspace",
            "Local inbox and 11 folders, explainable email classification, spam and potential phishing warnings, custom labels, and filters.",
        ),
        (
            "Advanced AI Assistant",
            "Email generation across 8 styles, rewriting and summarization, reply drafting, campaign strategy, and quality analysis.",
        ),
        (
            "Professional Composer & Campaigns",
            "10-category template gallery, rich formatting and TXT/HTML export, full campaign CRUD, statuses, and activity logs.",
        ),
        (
            "Analytics & Smart Automation",
            "Interactive 12-chart Plotly dashboard, filterable campaign analytics, send-time suggestions, and smart automation rules.",
        ),
    ]
    for col, (title, desc) in zip((c1, c2, c3, c4), highlights):
        with col:
            st.html(
                '<div class="mc-card" style="min-height:150px;">'
                f'<div style="font-weight:700;font-size:1rem;margin-bottom:0.45rem;">{title}</div>'
                f'<div style="font-size:0.88rem;color:{tokens["text_muted"]};line-height:1.5;">{desc}</div>'
                "</div>"
            )

    st.markdown("---")
    st.caption(
        f"MailCraft AI • Project ID `{PROJECT_ID}` • v{APP_VERSION} • "
        "Default engine: offline template-based NLP (optional LLM via env vars; no real emails sent)."
    )
