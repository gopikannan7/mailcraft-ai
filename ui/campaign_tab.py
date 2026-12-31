"""Campaign Management UI with CRUD, statuses, quality checks, and detail view."""

import streamlit as st

from src.campaign_manager import (
    CAMPAIGN_STATUSES,
    create_campaign,
    delete_campaign,
    duplicate_campaign,
    get_user_campaigns_file,
    load_campaigns,
    update_campaign,
)
from src.config import AUDIENCE_TYPES, CAMPAIGN_TYPES
from src.validators import ValidationError


def render_campaigns() -> None:
    """Render Campaign Management CRUD and Campaign Detail view."""
    user = st.session_state.get("current_user") or {}
    campaigns_file = str(get_user_campaigns_file(user.get("user_id")))
    campaigns = load_campaigns(campaigns_file)

    st.subheader("Campaign Management")
    st.caption("Create, organize, review quality checks, and track campaign statuses locally.")

    with st.expander("+ Create New Campaign", expanded=False):
        with st.form("create_campaign_form"):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Campaign Name *", placeholder="e.g., Q1 PulseCRM Onboarding")
                ctype = st.selectbox("Campaign Type", options=CAMPAIGN_TYPES)
                audience = st.selectbox("Target Audience", options=AUDIENCE_TYPES)
                status = st.selectbox("Status", options=CAMPAIGN_STATUSES)
            with c2:
                objective = st.text_input("Campaign Objective", placeholder="e.g., Activate new trial signups")
                subject = st.text_input("Primary Subject Line", placeholder="e.g., Welcome to PulseCRM")
                cta = st.text_input("Primary CTA", placeholder="e.g., Get Started")
            body = st.text_area("Email Content", height=120)
            notes = st.text_area("Campaign Notes", height=70)
            submitted = st.form_submit_button("Create Campaign", type="primary")
        if submitted:
            try:
                created = create_campaign(
                    campaigns_file=campaigns_file,
                    name=name,
                    campaign_type=ctype,
                    target_audience=audience,
                    objective=objective,
                    status=status,
                    subject=subject,
                    body=body,
                    cta=cta,
                    notes=notes,
                )
                st.session_state["selected_campaign_id"] = created["id"]
                st.success(f"Campaign '{created['name']}' created.")
                st.rerun()
            except ValidationError as exc:
                for err in exc.errors:
                    st.error(err)

    # Filter bar
    f1, f2 = st.columns(2)
    status_filter = f1.selectbox("Filter by Status", options=["All"] + list(CAMPAIGN_STATUSES))
    type_filter = f2.selectbox("Filter by Type", options=["All"] + list(CAMPAIGN_TYPES))

    filtered = [
        c for c in campaigns
        if (status_filter == "All" or c.get("status") == status_filter)
        and (type_filter == "All" or c.get("campaign_type") == type_filter)
    ]

    if not filtered:
        st.info("No campaigns match the current filter. Create one above to get started.")
        return

    for cmp in filtered:
        qc = cmp.get("quality_check", {})
        header = (
            f"[{cmp['status']}] {cmp['name']} — {cmp['campaign_type']} ({cmp['target_audience']}) "
            f"| Eng: {qc.get('engagement_score', 0)}/100 • Spam: {qc.get('spam_risk_level', 'Low')}"
        )
        with st.expander(header):
            st.markdown(
                f"**ID:** `{cmp['id']}` • **Created:** `{cmp['created_at'][:19]}` • **Updated:** `{cmp['updated_at'][:19]}`"
            )
            st.markdown(f"**Objective:** {cmp.get('objective') or 'N/A'}")
            st.markdown(f"**Notes:** {cmp.get('notes') or 'None'}")

            with st.form(f"edit_cmp_{cmp['id']}"):
                e1, e2 = st.columns(2)
                new_name = e1.text_input("Name", value=cmp["name"], key=f"nm_{cmp['id']}")
                new_status = e2.selectbox(
                    "Status",
                    options=CAMPAIGN_STATUSES,
                    index=CAMPAIGN_STATUSES.index(cmp["status"]) if cmp["status"] in CAMPAIGN_STATUSES else 0,
                    key=f"st_{cmp['id']}",
                )
                new_subj = st.text_input("Subject", value=cmp.get("subject", ""), key=f"sj_{cmp['id']}")
                new_body = st.text_area("Body", value=cmp.get("body", ""), height=110, key=f"bd_{cmp['id']}")
                new_cta = st.text_input("CTA", value=cmp.get("cta", ""), key=f"ct_{cmp['id']}")
                save_edit = st.form_submit_button("Save Changes")
            if save_edit:
                try:
                    update_campaign(
                        campaigns_file,
                        cmp["id"],
                        {"name": new_name, "status": new_status, "subject": new_subj, "body": new_body, "cta": new_cta},
                    )
                    st.success("Campaign updated.")
                    st.rerun()
                except ValidationError as exc:
                    for err in exc.errors:
                        st.error(err)

            b1, b2 = st.columns(2)
            if b1.button("Duplicate Campaign", key=f"dup_{cmp['id']}"):
                duplicate_campaign(campaigns_file, cmp["id"])
                st.success("Campaign duplicated.")
                st.rerun()
            with b2:
                if st.checkbox("Confirm delete", key=f"del_c_{cmp['id']}"):
                    if st.button("Delete Campaign", key=f"del_b_{cmp['id']}"):
                        delete_campaign(campaigns_file, cmp["id"])
                        st.success("Campaign deleted.")
                        st.rerun()

            st.markdown("**Activity History:**")
            for act in cmp.get("activity_history", []):
                st.caption(f"- {act}")
