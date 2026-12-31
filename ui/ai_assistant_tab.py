"""Advanced AI Assistant UI covering generation, rewriting, summarization, replies, strategy, and quality."""

import streamlit as st

from src.ai_assistant import (
    ASSISTANT_STYLES,
    REPLY_STYLES,
    REWRITE_ACTIONS,
    analyze_email_quality,
    generate_assistant_email,
    generate_reply,
    get_ai_provider_status,
    plan_campaign_strategy,
    rewrite_email,
    summarize_email,
)
from src.config import AUDIENCE_TYPES
from ui.styles import render_email_preview


def render_ai_assistant() -> None:
    """Render the 6-tab Advanced AI Assistant workspace."""
    st.subheader("AI Email Assistant")
    status = get_ai_provider_status(st.session_state.get("ai_provider_choice", "Template NLP (Offline)"))
    st.caption(
        f"Active Engine: **{status['provider']}** • "
        "All outputs are drafting suggestions; no emails are sent automatically."
    )

    tabs = st.tabs([
        "Generate",
        "Rewrite",
        "Summarize",
        "Reply Assistant",
        "Campaign Strategist",
        "Quality Analyzer",
    ])

    # 1. Generate
    with tabs[0]:
        with st.form("ai_gen_form"):
            c1, c2 = st.columns(2)
            with c1:
                product = st.text_input("Product / Service *", placeholder="e.g., PulseCRM")
                objective = st.text_input("Campaign Objective *", placeholder="e.g., Onboard new B2B trial signups")
                audience = st.selectbox("Target Audience", options=AUDIENCE_TYPES)
                style = st.selectbox("Writing Style", options=ASSISTANT_STYLES)
            with c2:
                message = st.text_area("Main Message *", height=100, placeholder="Automate customer follow-ups...")
                cta = st.text_input("CTA (Optional)", placeholder="e.g., Start Your Setup")
                keywords = st.text_input("Optional Keywords", placeholder="e.g., automation, pipeline")
                length = st.selectbox("Email Length", options=("Short", "Medium", "Detailed"), index=1)
            submitted = st.form_submit_button("Generate with AI Assistant", type="primary")
        if submitted:
            if not product.strip() or not message.strip():
                st.error("Product/Service and Main Message are required.")
            else:
                st.session_state["ai_gen_res"] = generate_assistant_email(
                    objective=objective, audience=audience, product_name=product,
                    main_message=message, style=style, cta_text=cta, keywords=keywords, length=length,
                )
        if res := st.session_state.get("ai_gen_res"):
            st.markdown(f"**Preview Text:** {res['preview_text']}")
            render_email_preview(res)

    # 2. Rewrite
    with tabs[1]:
        with st.form("ai_rewrite_form"):
            rw_subj = st.text_input("Original Subject", placeholder="e.g., Check out our tool")
            rw_body = st.text_area("Original Email Body", height=140)
            rw_action = st.selectbox("Rewrite Action", options=REWRITE_ACTIONS)
            rw_tone = st.selectbox("Target Tone (for Change the tone)", options=ASSISTANT_STYLES)
            rw_go = st.form_submit_button("Rewrite Email", type="primary")
        if rw_go:
            try:
                st.session_state["ai_rw_res"] = rewrite_email(rw_subj, rw_body, rw_action, rw_tone)
            except ValueError as exc:
                st.error(str(exc))
        if rw := st.session_state.get("ai_rw_res"):
            col_o, col_n = st.columns(2)
            with col_o:
                st.markdown("##### Original")
                st.text_area("Original", value=f"Subject: {rw['original_subject']}\n\n{rw['original_body']}", height=180, disabled=True)
            with col_n:
                st.markdown("##### Rewritten")
                st.text_area("Rewritten", value=f"Subject: {rw['rewritten_subject']}\n\n{rw['rewritten_body']}", height=180, disabled=True)
            for note in rw["notes"]:
                st.info(note)

    # 3. Summarize
    with tabs[2]:
        with st.form("ai_sum_form"):
            long_msg = st.text_area("Paste Long Email Message", height=160)
            sum_go = st.form_submit_button("Summarize Email", type="primary")
        if sum_go:
            try:
                st.session_state["ai_sum_res"] = summarize_email(long_msg)
            except ValueError as exc:
                st.error(str(exc))
        if sm := st.session_state.get("ai_sum_res"):
            st.markdown(f"**Short Summary:** {sm['short_summary']}")
            st.markdown("**Main Points:**")
            for pt in sm["main_points"]:
                st.write(f"- {pt}")
            if sm["important_dates"]:
                st.markdown(f"**Detected Dates:** {', '.join(sm['important_dates'])}")
            if sm["tasks"]:
                st.markdown("**Tasks Mentioned:**")
                for t in sm["tasks"]:
                    st.write(f"- {t}")
            if sm["questions"]:
                st.markdown("**Questions Requiring Response:**")
                for q in sm["questions"]:
                    st.write(f"- {q}")
            st.text_area("Suggested Reply (Review before use)", value=sm["suggested_reply"], height=120)

    # 4. Reply Assistant
    with tabs[3]:
        with st.form("ai_reply_form"):
            incoming = st.text_area("Incoming Message", height=130)
            rep_style = st.selectbox("Reply Style", options=REPLY_STYLES)
            rep_go = st.form_submit_button("Draft Reply", type="primary")
        if rep_go:
            st.session_state["ai_rep_res"] = generate_reply(incoming, rep_style)
        if rep := st.session_state.get("ai_rep_res"):
            st.info(rep["note"])
            st.text_area("Drafted Reply", value=rep["reply_text"], height=150)

    # 5. Campaign Strategist
    with tabs[4]:
        with st.form("ai_strat_form"):
            st_obj = st.text_area("Describe Your Business Objective", placeholder="e.g., Launch our new SaaS analytics dashboard to B2B teams")
            st_prod = st.text_input("Product / Brand Name", placeholder="e.g., PulseCRM")
            st_aud = st.selectbox("Target Audience", options=AUDIENCE_TYPES, key="strat_aud")
            st_go = st.form_submit_button("Plan Strategy", type="primary")
        if st_go:
            st.session_state["ai_strat_res"] = plan_campaign_strategy(st_obj, st_prod, st_aud)
        if st_res := st.session_state.get("ai_strat_res"):
            st.info(st_res["disclaimer"])
            st.markdown(f"**Suggested Campaign Type:** {st_res['campaign_type']} | **Tone:** {st_res['suggested_tone']}")
            st.markdown("**Subject Ideas:** " + " • ".join(st_res["subject_ideas"]))
            st.markdown("**CTA Ideas:** " + " • ".join(st_res["cta_ideas"]))
            st.dataframe(st_res["sequence_plan"], width="stretch", hide_index=True)

    # 6. Quality Analyzer
    with tabs[5]:
        with st.form("ai_qual_form"):
            q_subj = st.text_input("Subject Line")
            q_body = st.text_area("Email Body", height=140)
            q_cta = st.text_input("CTA Text")
            q_rec = st.text_input("Recipient Name (Optional)")
            q_go = st.form_submit_button("Analyze Quality", type="primary")
        if q_go:
            st.session_state["ai_qual_res"] = analyze_email_quality(q_subj, q_body, q_cta, q_rec)
        if ql := st.session_state.get("ai_qual_res"):
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Engagement Est.", f"{ql['engagement_score']}/100")
            m2.metric("Spam Score", f"{ql['spam_score']}/100 ({ql['spam_risk_level']})")
            m3.metric("Readability", ql["readability"]["readability_level"])
            m4.metric("Repeated Sentences", ql["repetition_count"])
            for g in ql["grammar_notes"]:
                st.write(f"- {g}")
            for tip in ql["tips"]:
                st.write(f"- {tip}")
