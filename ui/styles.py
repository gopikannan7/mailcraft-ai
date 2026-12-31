"""Shared styling, badge helpers, and email preview rendering for MailCraft AI."""

import html
import json
from typing import Any

import streamlit as st

from ui.theme import build_theme_css, get_brand_logo_img, get_theme_tokens


def get_active_theme() -> dict[str, str]:
    """Resolve the active theme tokens from Streamlit session state."""
    mode = st.session_state.get("theme_mode", "Light")
    accent = st.session_state.get("accent_color", "Indigo")
    return get_theme_tokens(theme_mode=mode, accent_name=accent)


def inject_custom_css() -> None:
    """Apply Light/Dark SaaS theme CSS from current session preferences."""
    tokens = get_active_theme()
    compact = bool(st.session_state.get("compact_layout", False))
    st.markdown(build_theme_css(tokens, compact=compact), unsafe_allow_html=True)


def render_brand_header(subtitle: str = "Intelligent Email Marketing Assistant") -> None:
    """Render the MailCraft AI SVG logo and header bar."""
    tokens = get_active_theme()
    logo_svg = get_brand_logo_img(size=38, accent_color=tokens["accent"])
    mode_label = html.escape(tokens["mode"])
    st.html(
        f'<div class="mc-header">'
        f'<div class="mc-brand">{logo_svg}'
        f'<div><h1 class="mc-title">MailCraft AI</h1>'
        f'<p class="mc-subtitle">{html.escape(subtitle)} • Template-based NLP Engine</p></div>'
        f"</div>"
        f'<span class="badge badge-accent">{mode_label} Mode</span>'
        f"</div>"
    )


def render_empty_state(title: str, message: str) -> None:
    """Render a clean, consistent empty-state card."""
    st.html(
        '<div class="mc-empty-state">'
        f'<div style="font-size:1.05rem;font-weight:600;margin-bottom:0.35rem;">{html.escape(title)}</div>'
        f'<div style="font-size:0.9rem;">{html.escape(message)}</div>'
        "</div>"
    )


def get_risk_badge_class(risk_level: str) -> str:
    """Return CSS badge class for a spam risk level."""
    normalized = str(risk_level).strip().lower()
    if normalized == "high":
        return "badge-high"
    if normalized == "medium":
        return "badge-medium"
    return "badge-low"


def format_email_download_text(email_data: dict[str, Any]) -> str:
    """Format a generated email dictionary as clean downloadable plain text."""
    if not isinstance(email_data, dict):
        return ""
    if email_data.get("complete_email"):
        return str(email_data["complete_email"])
    parts = [
        f"Subject: {email_data.get('subject', '')}",
        str(email_data.get("greeting", "")),
        str(email_data.get("body", "")),
        str(
            email_data.get("cta", {}).get("formatted", "")
            if isinstance(email_data.get("cta"), dict)
            else email_data.get("cta", "")
        ),
        str(email_data.get("signature", "")),
    ]
    return "\n\n".join(part for part in parts if part)


def format_sequence_download_text(sequence_result: dict[str, Any]) -> str:
    """Format a multi-email sequence dictionary as downloadable plain text."""
    if not isinstance(sequence_result, dict):
        return ""
    emails = sequence_result.get("emails", [])
    blocks: list[str] = []
    for item in emails:
        header = (
            f"=== Email {item.get('position', '')}: {item.get('stage', '')} "
            f"({item.get('suggested_delay', '')}) ==="
        )
        blocks.append(f"{header}\nPurpose: {item.get('purpose', '')}\n\n{item.get('complete_email', '')}")
    return "\n\n" + ("\n\n" + "-" * 60 + "\n\n").join(blocks)


def format_json_download(data: Any) -> str:
    """Serialize any result dictionary safely to formatted JSON for download."""
    return json.dumps(data, indent=2, ensure_ascii=False)


def render_email_preview(email_data: dict[str, Any], recipient_label: str = "") -> None:
    """Render a clean, HTML-escaped email-style preview card in Streamlit."""
    subject = html.escape(str(email_data.get("subject", "")))
    greeting = html.escape(str(email_data.get("greeting", "")))
    body_html = html.escape(str(email_data.get("body", ""))).replace("\n", "<br>")
    signature_html = html.escape(str(email_data.get("signature", ""))).replace("\n", "<br>")

    cta_info = email_data.get("cta", {})
    if isinstance(cta_info, dict):
        cta_label = html.escape(str(cta_info.get("label", "")))
        cta_url = html.escape(str(cta_info.get("url", "")))
    else:
        cta_label = html.escape(str(cta_info))
        cta_url = ""

    recipient_line = (
        f"<div><strong>To:</strong> {html.escape(recipient_label)}</div>"
        if recipient_label
        else ""
    )
    cta_html = (
        f'<div class="email-cta-box">{cta_label}</div>'
        + (f' <span style="font-size:0.82rem;opacity:0.75;">({cta_url})</span>' if cta_url else "")
        if cta_label
        else ""
    )

    card_html = (
        '<div class="email-card">'
        '<div class="email-meta">'
        f'<div class="email-subject">Subject: {subject}</div>'
        f"{recipient_line}"
        "</div>"
        f'<div class="email-body">{greeting}<br><br>{body_html}</div>'
        f"<div>{cta_html}</div>"
        f'<div class="email-signature">{signature_html}</div>'
        "</div>"
    )
    st.html(card_html)
