"""Gmail-inspired local Smart Mail Workspace UI."""

import streamlit as st

from src.classification_engine import (
    MAILBOX_FOLDERS,
    add_mailbox_message,
    classify_email_message,
    filter_mailbox_messages,
    get_user_mailbox_file,
    load_mailbox,
    save_mailbox,
)


def _update_message_flags(
    mailbox_file: str,
    mailbox: dict,
    msg_ids: set[str],
    updates: dict,
) -> None:
    """Apply flag or folder updates to selected messages and persist."""
    for msg in mailbox["messages"]:
        if msg["id"] in msg_ids:
            msg.update(updates)
    save_mailbox(mailbox_file, mailbox)


def render_smart_mail_workspace() -> None:
    """Render the local Gmail-inspired Smart Mail Workspace."""
    user = st.session_state.get("current_user") or {}
    mailbox_file = str(get_user_mailbox_file(user.get("user_id")))
    mailbox = load_mailbox(mailbox_file)
    messages = mailbox["messages"]
    all_labels = mailbox["labels"]

    st.subheader("Smart Mail Workspace")
    st.info(
        "**Local Email Workspace:** Operates offline on local JSON drafts and demonstration "
        "records. MailCraft AI does not connect to Gmail or send external emails."
    )

    nav_col, list_col = st.columns([1, 3.2])

    with nav_col:
        folder = st.radio("Folders", options=MAILBOX_FOLDERS, key="mailbox_folder")

        st.markdown("##### Custom Labels")
        new_label = st.text_input("New Label", placeholder="e.g., VIP", key="new_mailbox_label")
        if st.button("Add Label", width="stretch"):
            cleaned = new_label.strip()
            if cleaned and cleaned not in all_labels:
                all_labels.append(cleaned)
                save_mailbox(mailbox_file, mailbox)
                st.success(f"Added label '{cleaned}'.")
                st.rerun()

    with list_col:
        if folder == "Compose":
            st.markdown("#### Compose Local Message / Draft")
            with st.form("local_mail_compose"):
                recipient = st.text_input("To", placeholder="recipient@example.com")
                subject = st.text_input("Subject", placeholder="e.g., Follow-up on PulseCRM")
                body = st.text_area("Message Body", height=180)
                dest_folder = st.selectbox("Save Destination", options=("Drafts", "Scheduled", "Sent"))
                chosen_labels = st.multiselect("Labels", options=all_labels)
                submitted = st.form_submit_button("Save to Local Workspace", type="primary")
            if submitted:
                if not subject.strip() and not body.strip():
                    st.warning("Enter a subject or body before saving.")
                else:
                    msg = add_mailbox_message(
                        mailbox_file=mailbox_file,
                        sender_name=user.get("full_name", "Local User"),
                        sender_email=user.get("email", "local@mailcraft.local"),
                        recipient=recipient,
                        subject=subject,
                        body=body,
                        folder=dest_folder,
                        labels=chosen_labels,
                    )
                    st.success(
                        f"Saved to **{dest_folder}** (Classified as **{msg['classification']['category']}**)."
                    )
            return

        # Filters bar
        f1, f2, f3, f4 = st.columns([2, 1, 1, 1])
        search_q = f1.text_input("Search mail", placeholder="Sender, subject, or keyword")
        read_filter = f2.selectbox("Read Status", options=("All", "Unread", "Read"))
        label_filter = f3.selectbox("Label", options=["All"] + all_labels)
        risk_filter = f4.selectbox("Spam Risk", options=("All", "Low", "Medium", "High"))

        filtered = filter_mailbox_messages(
            messages,
            folder=folder,
            search_query=search_q,
            read_filter=read_filter,
            label_filter=label_filter,
            risk_filter=risk_filter,
        )

        st.caption(f"Showing **{len(filtered)}** message(s) in **{folder}**")

        if not filtered:
            st.info(f"No messages match your filters in {folder}.")
            return

        # Bulk selection & actions
        selected_ids = st.multiselect(
            "Select messages for bulk actions",
            options=[m["id"] for m in filtered],
            format_func=lambda mid: next(
                (f"{m['sender_name']} — {m['subject']}" for m in filtered if m["id"] == mid),
                mid,
            ),
        )
        if selected_ids:
            b1, b2, b3, b4 = st.columns(4)
            if b1.button("Mark Read", width="stretch"):
                _update_message_flags(mailbox_file, mailbox, set(selected_ids), {"is_read": True})
                st.rerun()
            if b2.button("Archive", width="stretch"):
                _update_message_flags(mailbox_file, mailbox, set(selected_ids), {"folder": "Archive"})
                st.rerun()
            if b3.button("Move to Spam", width="stretch"):
                _update_message_flags(mailbox_file, mailbox, set(selected_ids), {"folder": "Spam"})
                st.rerun()
            if b4.button("Move to Trash", width="stretch"):
                _update_message_flags(mailbox_file, mailbox, set(selected_ids), {"folder": "Trash"})
                st.rerun()

        # Message list & detail view
        for msg in filtered:
            cls = msg.get("classification") or classify_email_message(msg["subject"], msg["body"], msg["sender_email"])
            star_icon = "★" if msg.get("is_starred") else "☆"
            imp_icon = "⚡" if msg.get("is_important") else ""
            read_badge = "Read" if msg.get("is_read") else "UNREAD"
            header = (
                f"{star_icon} {imp_icon} [{read_badge}] {msg['sender_name']} — "
                f"{msg['subject']} ({cls['category']} • {msg['received_at']})"
            )
            with st.expander(header):
                st.markdown(f"**From:** {msg['sender_name']} `<{msg['sender_email']}>`")
                st.markdown(f"**Labels:** {', '.join(msg.get('labels', [])) or 'None'}")
                if cls.get("phishing_warning"):
                    st.error(f"**Potential Phishing Warning:** {cls['disclaimer']}")
                st.info(
                    f"**Classification:** {cls['category']} (Rule confidence: {cls['confidence']}) — "
                    + "; ".join(cls.get("reasons", []))
                )
                st.text_area("Message Content", value=msg["body"], height=130, disabled=True, key=f"mb_body_{msg['id']}")

                a1, a2, a3, a4, a5 = st.columns(5)
                if a1.button("Toggle Read", key=f"read_{msg['id']}"):
                    _update_message_flags(mailbox_file, mailbox, {msg["id"]}, {"is_read": not msg["is_read"]})
                    st.rerun()
                if a2.button("Toggle Star", key=f"star_{msg['id']}"):
                    _update_message_flags(mailbox_file, mailbox, {msg["id"]}, {"is_starred": not msg["is_starred"]})
                    st.rerun()
                if a3.button("Toggle Important", key=f"imp_{msg['id']}"):
                    _update_message_flags(mailbox_file, mailbox, {msg["id"]}, {"is_important": not msg["is_important"]})
                    st.rerun()
                if a4.button("Archive", key=f"arch_{msg['id']}"):
                    _update_message_flags(mailbox_file, mailbox, {msg["id"]}, {"folder": "Archive"})
                    st.rerun()
                if msg.get("folder") == "Trash":
                    if a5.button("Restore", key=f"rest_{msg['id']}"):
                        _update_message_flags(mailbox_file, mailbox, {msg["id"]}, {"folder": "Inbox"})
                        st.rerun()
                    if st.checkbox("Confirm permanent delete", key=f"del_chk_{msg['id']}"):
                        if st.button("Delete Forever", key=f"del_{msg['id']}"):
                            mailbox["messages"] = [m for m in mailbox["messages"] if m["id"] != msg["id"]]
                            save_mailbox(mailbox_file, mailbox)
                            st.rerun()
                else:
                    if a5.button("Trash", key=f"trash_{msg['id']}"):
                        _update_message_flags(mailbox_file, mailbox, {msg["id"]}, {"folder": "Trash"})
                        st.rerun()
