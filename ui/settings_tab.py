"""Settings and Personalisation UI covering Appearance, Email Defaults, AI, Notifications, and Data."""

import json

import streamlit as st

from src.ai_assistant import get_ai_provider_status
from src.auth import get_user_history_file
from src.config import SUPPORTED_TIMEZONES, SUPPORTED_TONES
from src.storage import clear_history, load_history, write_json
from ui.theme import ACCENT_PALETTES


def render_settings() -> None:
    """Render the 5-tab Settings and Personalisation centre."""
    user = st.session_state.get("current_user") or {}
    history_path = get_user_history_file(user.get("user_id"))

    st.subheader("Settings & Personalisation")
    st.caption("Customize appearance, default email settings, AI engine preferences, and local data.")

    tabs = st.tabs(["Appearance", "Email Defaults", "AI Settings", "Notifications", "Data Management"])

    with tabs[0]:
        def _sync_appearance() -> None:
            st.session_state["theme_mode"] = st.session_state["settings_theme_mode"]
            st.session_state["accent_color"] = st.session_state["settings_accent_color"]
            st.session_state["compact_layout"] = st.session_state["settings_compact_layout"]

        accent_keys = list(ACCENT_PALETTES.keys())
        st.radio(
            "Theme Mode",
            options=("Light", "Dark"),
            index=0 if st.session_state.get("theme_mode", "Light") == "Light" else 1,
            key="settings_theme_mode",
            horizontal=True,
            on_change=_sync_appearance,
        )
        curr_accent = st.session_state.get("accent_color", "Indigo")
        st.selectbox(
            "Accent Colour",
            options=accent_keys,
            index=accent_keys.index(curr_accent) if curr_accent in accent_keys else 0,
            key="settings_accent_color",
            on_change=_sync_appearance,
        )
        st.checkbox(
            "Compact Card Layout",
            value=bool(st.session_state.get("compact_layout", False)),
            key="settings_compact_layout",
            on_change=_sync_appearance,
        )

    with tabs[1]:
        st.selectbox("Default Writing Tone", options=SUPPORTED_TONES, key="pref_default_tone")
        st.selectbox("Default Timezone", options=SUPPORTED_TIMEZONES, key="pref_default_tz")
        st.text_input("Default Sender Name", value=user.get("full_name", ""), key="pref_sender_name")
        st.text_area("Default Signature", value=f"Best regards,\n{user.get('full_name', 'Marketing Team')}", key="pref_signature")

    with tabs[2]:
        provider = st.selectbox(
            "Preferred AI Provider",
            options=("Template NLP (Offline)", "OpenAI", "Gemini"),
            key="ai_provider_choice",
        )
        status = get_ai_provider_status(provider)
        st.info(
            f"**Active Engine:** {status['provider']}\n\n"
            f"OpenAI env key configured: `{status.get('openai_configured', False)}` | "
            f"Gemini env key configured: `{status.get('gemini_configured', False)}`"
        )
        st.caption("API keys are read only from backend environment variables and never exposed in the UI.")

    with tabs[3]:
        st.checkbox("Application Notifications", value=True, key="notif_app")
        st.checkbox("Draft Reminders", value=True, key="notif_drafts")
        st.checkbox("Campaign Reminders", value=True, key="notif_campaigns")
        st.checkbox("Spam & Quality Warnings", value=True, key="notif_quality")

    with tabs[4]:
        history = load_history(history_path)
        st.download_button(
            "Export History (.json)",
            data=json.dumps(history, indent=2, ensure_ascii=False),
            file_name="mailcraft_history_export.json",
            mime="application/json",
        )
        uploaded = st.file_uploader("Import History (.json)", type=["json"])
        if uploaded is not None:
            try:
                imported = json.loads(uploaded.read().decode("utf-8"))
                if isinstance(imported, list):
                    write_json(history_path, imported)
                    st.success(f"Imported {len(imported)} record(s) into history.")
                else:
                    st.error("Uploaded JSON must be a list of campaign records.")
            except Exception as exc:
                st.error(f"Could not import JSON: {exc}")

        st.markdown("---")
        confirm_clear = st.checkbox("Confirm clearing all campaign history", key="settings_clear_confirm")
        if st.button("Clear Campaign History", disabled=not confirm_clear):
            clear_history(history_path)
            st.session_state["use_sample_dashboard_data"] = False
            st.success("Campaign history cleared.")
