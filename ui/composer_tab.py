"""Professional Email Composer with formatting toolbar, undo/redo, and 10-template gallery."""

import html
from typing import Any

import streamlit as st

from src.campaign_manager import COMPOSER_TEMPLATES
from src.classification_engine import add_mailbox_message, get_user_mailbox_file
from ui.styles import render_email_preview


def _init_composer_state() -> None:
    """Initialize composer state, undo/redo stacks, and saved local drafts."""
    st.session_state.setdefault("comp_subject", "")
    st.session_state.setdefault("comp_to", "")
    st.session_state.setdefault("comp_cc", "")
    st.session_state.setdefault("comp_bcc", "")
    st.session_state.setdefault("comp_body", "")
    st.session_state.setdefault("comp_align", "Left")
    st.session_state.setdefault("comp_undo_stack", [])
    st.session_state.setdefault("comp_redo_stack", [])
    st.session_state.setdefault("comp_drafts", [])


def _push_undo() -> None:
    """Save current body snapshot before programmatic formatting edits."""
    st.session_state["comp_undo_stack"].append(st.session_state.get("comp_body", ""))
    st.session_state["comp_redo_stack"] = []


def _duplicate_composer_subject() -> None:
    """Safely duplicate the composer subject via button callback before widget instantiation."""
    current = st.session_state.get("comp_subject", "").strip()
    st.session_state["comp_subject"] = f"{current} (Copy)".strip()
    st.session_state["comp_dup_notice"] = True


def render_composer() -> None:
    """Render the Professional Email Composer and Template Gallery."""
    _init_composer_state()
    user = st.session_state.get("current_user") or {}
    mailbox_file = str(get_user_mailbox_file(user.get("user_id")))

    st.subheader("Professional Email Composer")
    st.caption("Draft, format, preview, and save emails locally. Templates are copied on load so originals stay untouched.")

    # Template Gallery
    with st.expander("Template Gallery (10 Categories)", expanded=False):
        cols = st.columns(2)
        for idx, tpl in enumerate(COMPOSER_TEMPLATES):
            with cols[idx % 2]:
                st.markdown(f"**{tpl['category']}** — {tpl['title']}")
                st.caption(f"Subject: {tpl['subject']}")
                if st.button("Use Template", key=f"use_tpl_{tpl['id']}"):
                    _push_undo()
                    st.session_state["comp_subject"] = tpl["subject"]
                    st.session_state["comp_body"] = tpl["body"] + f"\n\nCTA: {tpl['cta']}"
                    st.success(f"Loaded '{tpl['title']}' into composer (working copy).")
                    st.rerun()

    # Formatting & Undo/Redo Toolbar
    t1, t2, t3, t4, t5, t6, t7 = st.columns(7)
    if t1.button("Bold", width="stretch"):
        _push_undo()
        st.session_state["comp_body"] += " **bold text**"
        st.rerun()
    if t2.button("Italic", width="stretch"):
        _push_undo()
        st.session_state["comp_body"] += " *italic text*"
        st.rerun()
    if t3.button("List", width="stretch"):
        _push_undo()
        st.session_state["comp_body"] += "\n- List item 1\n- List item 2"
        st.rerun()
    if t4.button("Link", width="stretch"):
        _push_undo()
        st.session_state["comp_body"] += " [Learn More](https://example.com)"
        st.rerun()
    if t5.button("Signature", width="stretch"):
        _push_undo()
        sig = f"\n\nBest regards,\n{user.get('full_name', 'Marketing Team')}\n{user.get('organization', '')}".strip()
        st.session_state["comp_body"] += f"\n\n{sig}"
        st.rerun()
    if t6.button("Undo", disabled=not st.session_state["comp_undo_stack"], width="stretch"):
        st.session_state["comp_redo_stack"].append(st.session_state["comp_body"])
        st.session_state["comp_body"] = st.session_state["comp_undo_stack"].pop()
        st.rerun()
    if t7.button("Redo", disabled=not st.session_state["comp_redo_stack"], width="stretch"):
        st.session_state["comp_undo_stack"].append(st.session_state["comp_body"])
        st.session_state["comp_body"] = st.session_state["comp_redo_stack"].pop()
        st.rerun()

    # Main Editor Fields
    c1, c2 = st.columns([2, 1])
    with c1:
        st.text_input("Subject", key="comp_subject", placeholder="Enter email subject...")
        r1, r2, r3 = st.columns(3)
        r1.text_input("To", key="comp_to", placeholder="recipient@example.com")
        r2.text_input("CC", key="comp_cc", placeholder="cc@example.com")
        r3.text_input("BCC", key="comp_bcc", placeholder="bcc@example.com")
    with c2:
        st.selectbox("Alignment", options=("Left", "Center", "Right"), key="comp_align")
        body_text = st.session_state.get("comp_body", "")
        word_cnt = len(body_text.split()) if body_text.strip() else 0
        st.metric("Word / Char Count", f"{word_cnt}w / {len(body_text)}c")

    st.text_area("Email Body", key="comp_body", height=220, placeholder="Write or paste your email content...")

    # Action Buttons
    a1, a2, a3, a4 = st.columns(4)
    if a1.button("Save as Draft", type="primary", width="stretch"):
        msg = add_mailbox_message(
            mailbox_file=mailbox_file,
            sender_name=user.get("full_name", "Local User"),
            sender_email=user.get("email", "local@mailcraft.local"),
            recipient=st.session_state["comp_to"],
            subject=st.session_state["comp_subject"],
            body=st.session_state["comp_body"],
            folder="Drafts",
            labels=["Marketing"],
        )
        st.session_state["comp_drafts"].insert(0, msg)
        st.success("Saved draft to your local Smart Mail Workspace (Drafts).")

    a2.button("Duplicate Draft", width="stretch", on_click=_duplicate_composer_subject)
    if st.session_state.pop("comp_dup_notice", False):
        st.info("Duplicated subject in composer working copy.")

    plain_export = (
        f"Subject: {st.session_state['comp_subject']}\n"
        f"To: {st.session_state['comp_to']}\n"
        f"CC: {st.session_state['comp_cc']}\n"
        f"BCC: {st.session_state['comp_bcc']}\n\n"
        f"{st.session_state['comp_body']}"
    )
    a3.download_button(
        "Download (.txt)",
        data=plain_export,
        file_name="composer_draft.txt",
        mime="text/plain",
        width="stretch",
    )
    align_css = st.session_state["comp_align"].lower()
    html_export = (
        f"<html><body style='font-family:sans-serif;text-align:{align_css};'>"
        f"<h3>{html.escape(st.session_state['comp_subject'])}</h3>"
        f"<p>{html.escape(st.session_state['comp_body']).replace(chr(10), '<br>')}</p>"
        f"</body></html>"
    )
    a4.download_button(
        "Download (.html)",
        data=html_export,
        file_name="composer_draft.html",
        mime="text/html",
        width="stretch",
    )

    st.markdown("#### Live Preview")
    render_email_preview(
        {
            "subject": st.session_state["comp_subject"] or "(No Subject)",
            "greeting": "",
            "body": st.session_state["comp_body"],
            "cta": {},
            "signature": "",
        },
        recipient_label=st.session_state["comp_to"],
    )
