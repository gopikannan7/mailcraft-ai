"""Multi-Email Sequence Generator view for MailCraft AI."""

import streamlit as st

from src.auth import get_user_history_file
from src.config import AUDIENCE_TYPES, MAX_SEQUENCE_LENGTH, MIN_SEQUENCE_LENGTH, SUPPORTED_TONES
from src.email_generator import generate_sequence
from src.validators import ValidationError
from ui.styles import format_json_download, format_sequence_download_text, render_email_preview

SEQUENCE_CAMPAIGN_TYPES = (
    "Welcome sequence",
    "Promotional sequence",
    "Follow-up sequence",
    "Re-engagement sequence",
)

SEQUENCE_TYPE_MAP = {
    "Welcome sequence": "Welcome email",
    "Promotional sequence": "Promotional email",
    "Follow-up sequence": "Follow-up email",
    "Re-engagement sequence": "Re-engagement email",
}


def render_sequences() -> None:
    """Render the multi-email drip sequence form and step-by-step previews."""
    st.subheader("Multi-Email Sequences")
    st.caption(
        "Generate a progressive multi-step drip sequence using template-based NLP generation."
    )

    with st.form("sequence_generator_form"):
        col1, col2 = st.columns(2)
        with col1:
            product_name = st.text_input("Product / Service Name *", placeholder="e.g., PulseCRM")
            sequence_choice = st.selectbox("Sequence Type *", options=SEQUENCE_CAMPAIGN_TYPES)
            audience_type = st.selectbox("Target Audience *", options=AUDIENCE_TYPES)
            tone = st.selectbox("Tone *", options=SUPPORTED_TONES)
        with col2:
            description = st.text_area(
                "Product / Service Description *",
                height=110,
                placeholder="e.g., Automate customer follow-ups and organize pipeline notes in one workspace.",
            )
            sequence_length = st.slider(
                "Number of Emails in Sequence",
                min_value=MIN_SEQUENCE_LENGTH,
                max_value=MAX_SEQUENCE_LENGTH,
                value=3,
            )
            offer_details = st.text_input("Offer / Incentive (Optional)", placeholder="e.g., 14-day guided onboarding")
            cta_url = st.text_input("Website or CTA URL (Optional)", placeholder="https://example.com/start")

        save_to_history = st.checkbox("Save sequence emails to History", value=False)
        submitted = st.form_submit_button("Generate Sequence", type="primary", width="stretch")

    if submitted:
        payload = {
            "product_name": product_name,
            "description": description,
            "campaign_type": SEQUENCE_TYPE_MAP[sequence_choice],
            "tone": tone,
            "audience_type": audience_type,
            "offer_details": offer_details,
            "cta_url": cta_url,
            "sequence_length": sequence_length,
        }
        try:
            user = st.session_state.get("current_user") or {}
            history_file = get_user_history_file(user.get("user_id"))
            st.session_state["sequence_result"] = generate_sequence(
                payload, save_to_history=save_to_history, history_file=history_file
            )
            st.success(f"Generated {sequence_length}-email sequence successfully.")
        except ValidationError as exc:
            for err in exc.errors:
                st.error(err)
        except Exception as exc:
            st.error(f"Unexpected error during sequence generation: {exc}")

    seq_result = st.session_state.get("sequence_result")
    if not seq_result:
        return

    st.markdown("---")
    dcol1, dcol2 = st.columns(2)
    with dcol1:
        st.download_button(
            "Download Full Sequence (.txt)",
            data=format_sequence_download_text(seq_result),
            file_name="mailcraft_sequence.txt",
            mime="text/plain",
            width="stretch",
        )
    with dcol2:
        st.download_button(
            "Download Full Sequence (.json)",
            data=format_json_download(seq_result),
            file_name="mailcraft_sequence.json",
            mime="application/json",
            width="stretch",
        )

    for email_item in seq_result.get("emails", []):
        pos = email_item["position"]
        stage = email_item["stage"]
        delay = email_item["suggested_delay"]
        with st.expander(f"Email {pos}: {stage} — {delay}", expanded=(pos == 1)):
            st.markdown(f"**Purpose:** {email_item['purpose']}")
            st.markdown(f"**Suggested Delay:** {delay}")
            st.markdown(f"**Subject:** {email_item['subject']}")
            st.markdown(f"**CTA:** {email_item['cta']['formatted']}")
            render_email_preview(email_item)
