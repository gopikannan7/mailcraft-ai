"""A/B Testing view for comparing Variant A and Variant B."""

import streamlit as st

from src.auth import get_user_history_file
from src.config import AUDIENCE_TYPES, SUPPORTED_TONES
from src.email_generator import generate_ab_variants
from src.validators import ValidationError
from ui.generator_tab import GENERATOR_CAMPAIGN_TYPES
from ui.styles import get_risk_badge_class, render_email_preview


def render_ab_testing() -> None:
    """Render the A/B Testing form and side-by-side variant comparison."""
    st.subheader("A/B Testing Studio")
    st.caption(
        "Generate two distinct email variants (Variant A vs. Variant B) and compare them "
        "using heuristic engagement and spam-risk scores. These are drafting estimates, not "
        "real campaign performance."
    )

    with st.form("ab_testing_form"):
        col1, col2 = st.columns(2)
        with col1:
            product_name = st.text_input("Product / Service Name *", placeholder="e.g., PulseCRM")
            campaign_type = st.selectbox("Campaign Type *", options=GENERATOR_CAMPAIGN_TYPES)
            audience_type = st.selectbox("Target Audience *", options=AUDIENCE_TYPES)
            tone = st.selectbox("Tone *", options=SUPPORTED_TONES)
        with col2:
            description = st.text_area(
                "Product / Service Description *",
                height=110,
                placeholder="e.g., Automate customer follow-ups and organize pipeline notes in one workspace.",
            )
            offer_details = st.text_input("Offer Details (Optional)", placeholder="e.g., 14-day guided onboarding")
            cta_url = st.text_input("Website or CTA URL (Optional)", placeholder="https://example.com/start")
            recipient_name = st.text_input("Recipient Name (Optional)", placeholder="e.g., Sarah")

        save_to_history = st.checkbox("Save both variants to History", value=False)
        submitted = st.form_submit_button("Generate A/B Variants", type="primary", width="stretch")

    if submitted:
        payload = {
            "product_name": product_name,
            "description": description,
            "campaign_type": campaign_type,
            "tone": tone,
            "audience_type": audience_type,
            "recipient_name": recipient_name,
            "offer_details": offer_details,
            "cta_url": cta_url,
        }
        try:
            user = st.session_state.get("current_user") or {}
            history_file = get_user_history_file(user.get("user_id"))
            st.session_state["ab_test_result"] = generate_ab_variants(
                payload, save_to_history=save_to_history, history_file=history_file
            )
            st.success("Generated Variant A and Variant B successfully.")
        except ValidationError as exc:
            for err in exc.errors:
                st.error(err)
        except Exception as exc:
            st.error(f"Unexpected error during A/B generation: {exc}")

    ab_result = st.session_state.get("ab_test_result")
    if not ab_result:
        return

    st.info(ab_result["comparison_note"])

    var_a = ab_result["variant_a"]
    var_b = ab_result["variant_b"]

    col_a, col_b = st.columns(2)
    for col, label, var in ((col_a, "Variant A (Direct Opening)", var_a), (col_b, "Variant B (Question Hook)", var_b)):
        with col:
            st.markdown(f"#### {label}")
            eng = var["engagement_estimate"]
            spam = var["spam_analysis"]
            badge_cls = get_risk_badge_class(spam["risk_level"])

            st.metric("Heuristic Engagement", f"{eng['score']} / 100", delta=eng["rating"])
            st.markdown(
                f"**Spam Risk:** <span class='badge {badge_cls}'>{spam['risk_level']} ({spam['score']}/100)</span>",
                unsafe_allow_html=True,
            )
            render_email_preview(var)

            with st.expander(f"{label} — Improvement Suggestions"):
                if eng["tips"]:
                    for tip in eng["tips"]:
                        st.write(f"- {tip}")
                else:
                    st.write("- No immediate improvements suggested.")

    st.markdown("#### Key Differences Between Variants")
    for diff in ab_result["differences"]:
        st.write(f"- {diff}")
