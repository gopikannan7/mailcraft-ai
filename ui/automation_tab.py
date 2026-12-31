"""Smart Automation & Workspace Reminders UI."""

import streamlit as st

from src.campaign_manager import get_user_campaigns_file, load_campaigns
from src.auth import get_user_history_file
from src.notification_service import (
    AUTOMATION_TYPES,
    create_automation_rule,
    delete_automation_rule,
    evaluate_workspace_alerts,
    get_user_automations_file,
    load_automation_rules,
    toggle_automation_rule,
)
from src.storage import load_history
from src.validators import ValidationError


def render_automation() -> None:
    """Render local automation rule planner and workspace quality alerts."""
    user = st.session_state.get("current_user") or {}
    rules_file = str(get_user_automations_file(user.get("user_id")))
    rules = load_automation_rules(rules_file)
    history = load_history(get_user_history_file(user.get("user_id")))
    campaigns = load_campaigns(get_user_campaigns_file(user.get("user_id")))

    st.subheader("Smart Automation")
    st.info(
        "**Local Workspace Automation:** Rules below manage local reminders, sequence plans, "
        "and quality checks. MailCraft AI does not send external emails automatically."
    )

    st.markdown("#### Active Workspace Alerts")
    for alert in evaluate_workspace_alerts(history, campaigns):
        if alert["severity"] == "warning":
            st.warning(f"**{alert['title']}:** {alert['detail']}")
        elif alert["severity"] == "success":
            st.success(f"**{alert['title']}:** {alert['detail']}")
        else:
            st.info(f"**{alert['title']}:** {alert['detail']}")

    st.markdown("#### Create Automation Rule")
    with st.form("create_automation_form"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("Rule Name *", placeholder="e.g., 3-Day Welcome Follow-Up")
            rule_type = st.selectbox("Automation Type", options=AUTOMATION_TYPES)
        with c2:
            trigger = st.text_input("Trigger Condition", value="When campaign enters Draft or Scheduled")
            delay_days = st.number_input("Suggested Delay (days)", min_value=0, max_value=30, value=2)
        submitted = st.form_submit_button("Save Automation Rule", type="primary")

    if submitted:
        try:
            create_automation_rule(rules_file, name=name, rule_type=rule_type, trigger_condition=trigger, delay_days=int(delay_days))
            st.success("Automation rule saved.")
            st.rerun()
        except ValidationError as exc:
            for err in exc.errors:
                st.error(err)

    st.markdown("#### Configured Rules")
    if not rules:
        st.caption("No automation rules configured yet.")
        return

    for rule in rules:
        status_lbl = "Enabled" if rule.get("enabled") else "Paused"
        with st.expander(f"[{status_lbl}] {rule['name']} — {rule['rule_type']}"):
            st.markdown(f"**Trigger:** {rule['trigger_condition']} | **Delay:** {rule['delay_days']} day(s)")
            b1, b2 = st.columns(2)
            if b1.button("Toggle Enable/Pause", key=f"tog_{rule['id']}"):
                toggle_automation_rule(rules_file, rule["id"])
                st.rerun()
            if b2.button("Delete Rule", key=f"del_r_{rule['id']}"):
                delete_automation_rule(rules_file, rule["id"])
                st.rerun()
