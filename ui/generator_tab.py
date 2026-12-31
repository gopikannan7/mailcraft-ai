"""Single Email Generator view for MailCraft AI."""

import streamlit as st

from src.auth import get_user_history_file
from src.config import AUDIENCE_TYPES, SUPPORTED_TIMEZONES, SUPPORTED_TONES
from src.email_generator import generate_email
from src.send_time_advisor import recommend_send_time
from src.validators import ValidationError
from ui.styles import (
    format_email_download_text,
    format_json_download,
    get_risk_badge_class,
    render_email_preview,
)

GENERATOR_CAMPAIGN_TYPES = (
    "Welcome email",
    "Promotional email",
    "Newsletter",
    "Follow-up email",
    "Re-engagement email",
    "Product Launch",
)


def render_email_generator() -> None:
    """Render the campaign input form, email preview, and heuristic insights."""
    st.subheader("Email Generator")
    st.caption(
        "Template-based NLP generation. Fill in your campaign details below to draft a "
        "personalized email with spam, engagement, and send-time guidance."
    )

    with st.form("email_generator_form"):
        st.markdown("##### 1. Campaign & Product Details")
        col1, col2 = st.columns(2)
        with col1:
            product_name = st.text_input(
                "Product / Service Name *",
                placeholder="e.g., PulseCRM",
                help="Required. Name of the product, service, or newsletter.",
            )
            campaign_type = st.selectbox(
                "Campaign Type *",
                options=GENERATOR_CAMPAIGN_TYPES,
                help="Determines email structure, opening hook, and CTA style.",
            )
            audience_type = st.selectbox(
                "Target Audience *",
                options=AUDIENCE_TYPES,
                help="Used to tailor messaging and send-time recommendations.",
            )
            tone = st.selectbox(
                "Tone *",
                options=SUPPORTED_TONES,
                help="Controls greeting, sign-off, and phrasing style.",
            )

        with col2:
            description = st.text_area(
                "Product / Service Description *",
                height=120,
                placeholder="e.g., Automate customer follow-ups and organize pipeline notes in one workspace.",
                help="Required. Summarize key benefits; avoid unsupported claims.",
            )
            cta_url = st.text_input(
                "Website or CTA URL (Optional)",
                placeholder="https://example.com/start",
                help="Must start with http:// or https:// if provided.",
            )
            offer_details = st.text_input(
                "Additional Campaign Instructions / Offer Details (Optional)",
                placeholder="e.g., 14-day guided onboarding or 20% annual discount",
                help="Optional offer or key instruction included in the email body.",
            )

        st.markdown("##### 2. Recipient & Sender Details (Optional)")
        rcol1, rcol2, rcol3 = st.columns(3)
        with rcol1:
            recipient_name = st.text_input("Recipient Name", placeholder="e.g., Sarah")
            recipient_company = st.text_input("Company Name", placeholder="e.g., Acme Corp")
        with rcol2:
            sender_name = st.text_input("Sender Name", placeholder="e.g., Alex Rivera")
            sender_title = st.text_input("Sender Designation", placeholder="e.g., Product Specialist")
        with rcol3:
            sender_company = st.text_input("Sender Company", placeholder="e.g., PulseCRM")
            sender_email = st.text_input("Sender Email", placeholder="e.g., alex@pulsecrm.com")

        tcol1, tcol2 = st.columns([2, 1])
        with tcol1:
            timezone = st.selectbox("Preferred Timezone for Send-Time Advice", options=SUPPORTED_TIMEZONES)
        with tcol2:
            save_to_history = st.checkbox("Save to History", value=True)

        submitted = st.form_submit_button("Generate Email", type="primary", width="stretch")

    if submitted:
        payload = {
            "product_name": product_name,
            "description": description,
            "campaign_type": campaign_type,
            "tone": tone,
            "audience_type": audience_type,
            "recipient_name": recipient_name,
            "recipient_company": recipient_company,
            "offer_details": offer_details,
            "cta_url": cta_url,
            "sender_name": sender_name,
            "sender_title": sender_title,
            "sender_company": sender_company,
            "sender_email": sender_email,
        }
        try:
            user = st.session_state.get("current_user") or {}
            history_file = get_user_history_file(user.get("user_id"))
            result = generate_email(payload, save_to_history=save_to_history, history_file=history_file)
            result["send_time_recommendation"] = recommend_send_time(
                audience_type=audience_type,
                campaign_type=result["campaign_type"],
                timezone=timezone,
            )
            result["recipient_display"] = (
                f"{recipient_name} ({recipient_company})"
                if recipient_name and recipient_company
                else (recipient_name or recipient_company or f"{audience_type} Recipient")
            )
            st.session_state["generated_email_result"] = result
            st.session_state["generated_email_payload"] = payload
            st.success("Email generated successfully!" + (" Saved to history." if save_to_history else ""))
        except ValidationError as exc:
            for err in exc.errors:
                st.error(err)
        except Exception as exc:
            st.error(f"Unexpected error while generating email: {exc}")

    # Render persisted email result from session state so tab switches don't lose it
    result = st.session_state.get("generated_email_result")
    if not result:
        return

    st.markdown("---")
    st.markdown("#### Generated Email Preview")

    # Allow switching among generated subject line options without regenerating the whole email
    subject_options = result.get("subject_options", [result["subject"]])
    selected_subject = st.selectbox(
        "Choose Subject Line Option",
        options=subject_options,
        index=subject_options.index(result["subject"]) if result["subject"] in subject_options else 0,
        key="selected_subject_preview",
    )
    preview_data = dict(result, subject=selected_subject)

    render_email_preview(preview_data, recipient_label=result.get("recipient_display", ""))

    # Download & Copy actions
    dcol1, dcol2 = st.columns(2)
    with dcol1:
        st.download_button(
            "Download Email (.txt)",
            data=format_email_download_text(preview_data),
            file_name="mailcraft_email.txt",
            mime="text/plain",
            width="stretch",
        )
    with dcol2:
        st.download_button(
            "Download Email (.json)",
            data=format_json_download(preview_data),
            file_name="mailcraft_email.json",
            mime="application/json",
            width="stretch",
        )

    with st.expander("Copy Plain-Text Email & Component Breakdown"):
        st.code(format_email_download_text(preview_data), language="text")
        st.markdown(f"**Greeting:** {result['greeting']}")
        st.markdown(f"**CTA:** {result['cta']['formatted']}")
        st.markdown(f"**Signature:**\n```\n{result['signature']}\n```")

    # Heuristic insights row
    st.markdown("#### Heuristic Quality & Send-Time Insights")
    spam = result["spam_analysis"]
    eng = result["engagement_estimate"]
    send_time = result["send_time_recommendation"]

    mcol1, mcol2, mcol3 = st.columns(3)
    with mcol1:
        badge_cls = get_risk_badge_class(spam["risk_level"])
        st.markdown(
            f"**Spam Risk:** <span class='badge {badge_cls}'>{spam['risk_level']} ({spam['score']}/100)</span>",
            unsafe_allow_html=True,
        )
        st.caption(spam["disclaimer"])
    with mcol2:
        st.metric("Heuristic Engagement", f"{eng['score']} / 100", delta=eng["rating"])
        st.caption(eng["note"])
    with mcol3:
        st.markdown(f"**Best Days:** {', '.join(send_time['best_days'])}")
        st.markdown(f"**Windows ({send_time['timezone']}):** {', '.join(send_time['best_windows'])}")
        st.caption(send_time["campaign_tip"])
