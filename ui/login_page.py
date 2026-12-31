"""Login, registration, password reset, and user profile views for MailCraft AI."""

import streamlit as st

from src.auth import (
    SUPPORTED_LANGUAGES,
    authenticate_user,
    change_user_password,
    create_demo_user,
    get_user_initials,
    register_user,
    request_password_reset,
    update_user_profile,
)
from src.config import SUPPORTED_TIMEZONES, SUPPORTED_TONES
from src.validators import ValidationError
from ui.styles import get_active_theme
from ui.theme import get_brand_logo_img


def render_login_page() -> None:
    """Render Login, Registration, and offline Password Reset tabs."""
    tokens = get_active_theme()

    top_left, top_right = st.columns([4, 1])
    with top_left:
        st.html(
            f'<div style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.5rem;">'
            f'{get_brand_logo_img(size=36, accent_color=tokens["accent"])}'
            f'<div><h2 style="margin:0;">Account Access</h2>'
            f'<p style="margin:0;font-size:0.9rem;color:{tokens["text_muted"]};">Sign in, create a local account, or enter the demo workspace.</p></div>'
            f"</div>"
        )
    with top_right:
        if st.button("Back to Welcome", width="stretch"):
            st.session_state["auth_view"] = "landing"
            st.rerun()

    default_mode = st.session_state.get("auth_mode", "Login")
    mode = st.radio(
        "Select Action",
        options=("Login", "Register", "Reset Password"),
        index=("Login", "Register", "Reset Password").index(default_mode)
        if default_mode in ("Login", "Register", "Reset Password")
        else 0,
        horizontal=True,
        key="auth_mode_radio",
    )

    show_pwd = st.checkbox("Show password", value=False, key="auth_show_pwd")
    pwd_type = "default" if show_pwd else "password"

    if mode == "Login":
        with st.form("login_form"):
            email = st.text_input("Email Address", placeholder="you@company.com")
            password = st.text_input("Password", type=pwd_type, placeholder="Enter your password")
            remember_me = st.checkbox("Keep session active in this browser tab", value=True)
            submitted = st.form_submit_button("Sign In", type="primary", width="stretch")

        if submitted:
            try:
                user = authenticate_user(email=email, password=password)
                st.session_state["current_user"] = user
                st.session_state["remember_session"] = remember_me
                st.session_state["auth_view"] = "workspace"
                st.success(f"Welcome back, {user['full_name']}!")
                st.rerun()
            except ValidationError as exc:
                for err in exc.errors:
                    st.error(err)

        st.markdown("---")
        if st.button("Continue with Local Demo Workspace", width="stretch"):
            st.session_state["current_user"] = create_demo_user()
            st.session_state["auth_view"] = "workspace"
            st.rerun()
        st.caption(
            "Demo workspace is for local evaluation only and is clearly separated from production authentication."
        )

    elif mode == "Register":
        with st.form("register_form"):
            c1, c2 = st.columns(2)
            with c1:
                full_name = st.text_input("Full Name *", placeholder="e.g., Priya Nair")
                email = st.text_input("Email Address *", placeholder="priya@company.com")
                password = st.text_input("Password * (min 8 chars)", type=pwd_type)
            with c2:
                organization = st.text_input("Organization Name", placeholder="e.g., BrightLabs")
                timezone_name = st.selectbox("Preferred Timezone", options=SUPPORTED_TIMEZONES)
                default_tone = st.selectbox("Default Email Tone", options=SUPPORTED_TONES)
            submitted = st.form_submit_button("Create Account", type="primary", width="stretch")

        if submitted:
            try:
                user = register_user(
                    full_name=full_name,
                    email=email,
                    password=password,
                    organization=organization,
                    timezone_name=timezone_name,
                    default_tone=default_tone,
                )
                st.session_state["current_user"] = user
                st.session_state["auth_view"] = "workspace"
                st.success("Account created and signed in!")
                st.rerun()
            except ValidationError as exc:
                for err in exc.errors:
                    st.error(err)

    else:
        st.info(
            "Honest offline status: MailCraft AI runs locally without an external email server, "
            "so automated reset emails are not sent."
        )
        with st.form("reset_password_form"):
            reset_email = st.text_input("Registered Email Address", placeholder="you@company.com")
            submitted = st.form_submit_button("Check Reset Status", width="stretch")
        if submitted:
            try:
                info = request_password_reset(reset_email)
                st.warning(info["message"])
            except ValidationError as exc:
                for err in exc.errors:
                    st.error(err)


def render_profile_page() -> None:
    """Render the User Profile & Preferences management page."""
    user = st.session_state.get("current_user")
    if not user:
        st.warning("Please sign in to view your profile.")
        return

    tokens = get_active_theme()
    initials = get_user_initials(user.get("full_name", "MC"))

    st.subheader("User Profile")
    st.html(
        f'<div class="mc-card" style="display:flex;align-items:center;gap:1rem;">'
        f'<div style="width:52px;height:52px;border-radius:999px;background:{tokens["accent"]};'
        f'color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:1.15rem;">'
        f"{initials}</div>"
        f'<div><div style="font-size:1.1rem;font-weight:700;">{user.get("full_name", "")}</div>'
        f'<div style="font-size:0.9rem;color:{tokens["text_muted"]};">{user.get("email", "")} • {user.get("organization", "")}</div>'
        f"</div></div>"
    )

    if user.get("is_demo"):
        st.info("You are using the **Local Demo Workspace**. Profile changes apply to the current session.")

    with st.form("profile_update_form"):
        c1, c2 = st.columns(2)
        with c1:
            full_name = st.text_input("Full Name", value=user.get("full_name", ""))
            organization = st.text_input("Organization Name", value=user.get("organization", ""))
            timezone_name = st.selectbox(
                "Preferred Timezone",
                options=SUPPORTED_TIMEZONES,
                index=SUPPORTED_TIMEZONES.index(user.get("timezone", "UTC"))
                if user.get("timezone") in SUPPORTED_TIMEZONES
                else 0,
            )
        with c2:
            language = st.selectbox(
                "Preferred Language",
                options=SUPPORTED_LANGUAGES,
                index=SUPPORTED_LANGUAGES.index(user.get("language", "English"))
                if user.get("language") in SUPPORTED_LANGUAGES
                else 0,
            )
            default_tone = st.selectbox(
                "Default Email Tone",
                options=SUPPORTED_TONES,
                index=SUPPORTED_TONES.index(user.get("default_tone", "Professional"))
                if user.get("default_tone") in SUPPORTED_TONES
                else 0,
            )

        notif = user.get("notifications", {})
        st.markdown("##### Notification Preferences")
        n1, n2, n3 = st.columns(3)
        draft_rem = n1.checkbox("Draft Reminders", value=bool(notif.get("draft_reminders", True)))
        spam_alerts = n2.checkbox("Spam-Risk Alerts", value=bool(notif.get("spam_alerts", True)))
        camp_updates = n3.checkbox("Campaign Updates", value=bool(notif.get("campaign_updates", True)))

        save_profile = st.form_submit_button("Save Profile", type="primary", width="stretch")

    if save_profile:
        try:
            updated = update_user_profile(
                user["user_id"],
                {
                    "full_name": full_name,
                    "organization": organization,
                    "timezone": timezone_name,
                    "language": language,
                    "default_tone": default_tone,
                    "notifications": {
                        "draft_reminders": draft_rem,
                        "spam_alerts": spam_alerts,
                        "campaign_updates": camp_updates,
                    },
                },
            )
            st.session_state["current_user"] = updated
            st.success("Profile preferences saved.")
        except ValidationError as exc:
            for err in exc.errors:
                st.error(err)

    if not user.get("is_demo"):
        st.markdown("#### Change Password")
        with st.form("change_password_form"):
            curr_pwd = st.text_input("Current Password", type="password")
            new_pwd = st.text_input("New Password (min 8 chars)", type="password")
            pwd_submit = st.form_submit_button("Update Password")
        if pwd_submit:
            try:
                change_user_password(user["user_id"], curr_pwd, new_pwd)
                st.success("Password updated successfully.")
            except ValidationError as exc:
                for err in exc.errors:
                    st.error(err)
