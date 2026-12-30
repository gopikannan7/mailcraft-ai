"""Shared styling, badge helpers, and email preview rendering for MailCraft AI."""

import html
import json
from typing import Any

import streamlit as st


def inject_custom_css() -> None:
    """Apply clean SaaS-style typography, spacing, and card styling."""
    st.markdown(
        """
        <style>
        .main-header {
            padding: 0.75rem 0 1rem 0;
            border-bottom: 1px solid #e5e7eb;
            margin-bottom: 1.25rem;
        }
        .main-title {
            font-size: 2rem;
            font-weight: 700;
            color: #0f172a;
            margin: 0;
            line-height: 1.2;
        }
        .main-subtitle {
            font-size: 1rem;
            color: #475569;
            margin: 0.25rem 0 0 0;
        }
        .email-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 1.25rem 1.5rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
            margin-bottom: 1rem;
        }
        .email-meta {
            border-bottom: 1px solid #f1f5f9;
            padding-bottom: 0.75rem;
            margin-bottom: 1rem;
            font-size: 0.92rem;
            color: #334155;
        }
        .email-subject {
            font-size: 1.05rem;
            font-weight: 600;
            color: #0f172a;
            margin-bottom: 0.25rem;
        }
        .email-body {
            font-size: 0.96rem;
            line-height: 1.6;
            color: #1e293b;
            white-space: pre-wrap;
        }
        .email-cta-box {
            display: inline-block;
            margin: 1rem 0;
            padding: 0.55rem 1.1rem;
            background-color: #2563eb;
            color: #ffffff;
            border-radius: 6px;
            font-weight: 600;
            font-size: 0.92rem;
            text-decoration: none;
        }
        .email-signature {
            border-top: 1px solid #f1f5f9;
            padding-top: 0.75rem;
            margin-top: 0.5rem;
            font-size: 0.9rem;
            color: #475569;
            white-space: pre-wrap;
        }
        .badge {
            display: inline-block;
            padding: 0.2rem 0.65rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
        }
        .badge-low { background-color: #dcfce7; color: #166534; }
        .badge-medium { background-color: #fef9c3; color: #854d0e; }
        .badge-high { background-color: #fee2e2; color: #991b1b; }
        </style>
        """,
        unsafe_allow_html=True,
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
        str(email_data.get("cta", {}).get("formatted", "") if isinstance(email_data.get("cta"), dict) else email_data.get("cta", "")),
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
        + (f' <span style="font-size:0.82rem;color:#64748b;">({cta_url})</span>' if cta_url else "")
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
