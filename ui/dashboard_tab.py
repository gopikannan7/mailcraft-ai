"""Advanced interactive Dashboard with 10 KPIs, 12 Plotly charts, AI Insights, and activity feed."""

from datetime import datetime, timedelta, timezone
from typing import Any

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.analytics import (
    compute_dashboard_kpis,
    create_sample_demo_dataset,
    generate_smart_insights,
    prepare_dashboard_chart_data,
)
from src.auth import get_user_history_file
from src.storage import load_history
from ui.styles import get_active_theme, render_empty_state


def _apply_plotly_theme(fig: go.Figure, tokens: dict[str, str], title: str) -> go.Figure:
    """Apply transparent, Light/Dark-compatible styling to any Plotly figure."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color=tokens["text"])),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=tokens["text"], size=12),
        margin=dict(l=20, r=20, t=42, b=20),
        legend=dict(font=dict(color=tokens["text"])),
        xaxis=dict(
            gridcolor=tokens["border"],
            zerolinecolor=tokens["border"],
            tickfont=dict(color=tokens["text"]),
            title=dict(font=dict(color=tokens["text"])),
        ),
        yaxis=dict(
            gridcolor=tokens["border"],
            zerolinecolor=tokens["border"],
            tickfont=dict(color=tokens["text"]),
            title=dict(font=dict(color=tokens["text"])),
        ),
    )
    return fig


def _render_kpi_card(label: str, value: Any, tooltip: str) -> None:
    """Render a styled KPI card with hover tooltip."""
    st.html(
        f'<div class="mc-kpi-card" title="{tooltip}">'
        f'<div class="mc-kpi-label">{label}</div>'
        f'<div class="mc-kpi-value">{value}</div>'
        "</div>"
    )


def _filter_records(records: list[dict[str, Any]], search_query: str, date_range: str) -> list[dict[str, Any]]:
    """Filter campaign records by search text and selected date window."""
    filtered = list(records)
    now = datetime.now(timezone.utc)

    if date_range == "Last 7 Days":
        cutoff = now - timedelta(days=7)
        filtered = [
            r for r in filtered
            if not r.get("created_at") or datetime.fromisoformat(str(r["created_at"]).replace("Z", "+00:00")) >= cutoff
        ]
    elif date_range == "Last 30 Days":
        cutoff = now - timedelta(days=30)
        filtered = [
            r for r in filtered
            if not r.get("created_at") or datetime.fromisoformat(str(r["created_at"]).replace("Z", "+00:00")) >= cutoff
        ]

    q = search_query.strip().lower()
    if q:
        filtered = [
            r for r in filtered
            if q in str(r.get("subject", "")).lower()
            or q in str(r.get("product_name", "")).lower()
            or q in str(r.get("campaign_type", "")).lower()
            or q in str(r.get("tone", "")).lower()
        ]
    return filtered


def navigate_to_email_generator() -> None:
    """Safely navigate to Email Generator before the next rerun instantiates nav_page."""
    st.session_state["nav_page"] = "Email Generator"


def render_dashboard() -> None:
    """Render the full Stage 4 Dashboard with KPIs, 12 charts, AI Insights, and activity."""
    tokens = get_active_theme()
    user = st.session_state.get("current_user") or {}
    full_name = user.get("full_name", "Marketer")
    workspace_name = user.get("organization", "MailCraft Workspace")
    today_str = datetime.now().strftime("%A, %b %d, %Y")

    # A. Dashboard Header
    h1, h2 = st.columns([3, 1])
    with h1:
        st.markdown(f"### Welcome back, {full_name}")
        st.caption(f"{today_str} • Workspace: **{workspace_name}**")
    with h2:
        st.button(
            "+ Create Campaign",
            type="primary",
            width="stretch",
            on_click=navigate_to_email_generator,
        )

    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        search_q = st.text_input("Search campaigns, subjects, or tones", placeholder="e.g., PulseCRM or Welcome")
    with f2:
        date_range = st.selectbox("Date Range", options=("All Time", "Last 30 Days", "Last 7 Days"))
    with f3:
        use_sample = st.session_state.get("use_sample_dashboard_data", False)
        if use_sample:
            if st.button("Exit Sample Data", width="stretch"):
                st.session_state["use_sample_dashboard_data"] = False
                st.rerun()
        else:
            st.caption("Heuristic estimates only")

    history_path = get_user_history_file(user.get("user_id"))
    raw_records = load_history(history_path)

    if use_sample:
        raw_records = create_sample_demo_dataset()
        st.info(
            "**Sample Demonstration Mode:** Viewing clearly labelled `[Sample]` data so you can "
            "explore all 12 charts. Click **Exit Sample Data** above to return to your own records."
        )

    records = _filter_records(raw_records, search_q, date_range)
    kpis = compute_dashboard_kpis(records)

    # B. 10 KPI Cards (5 x 2 grid)
    st.markdown("#### Key Performance Indicators (Drafting & Heuristic Metrics)")
    kpi_items = [
        ("Total Campaigns", kpis["total_campaigns"], "Distinct products/campaigns drafted."),
        ("Emails Drafted", kpis["total_emails_drafted"], "Total email records stored."),
        ("Active Campaigns", kpis["active_campaigns"], "Items in Active, Ready, or Scheduled status."),
        ("Completed", kpis["completed_campaigns"], "Items marked Completed."),
        ("Avg Engagement Est.", f"{kpis['avg_engagement_estimate']}/100", "Mean heuristic engagement score (estimate only)."),
        ("Avg Spam Score", f"{kpis['avg_spam_risk_score']}/100", "Mean rule-based spam-risk score (lower is better)."),
        ("A/B Variants", kpis["total_ab_tests"], "Generated A/B variant records."),
        ("Passed Checks", kpis["successful_validation_checks"], "Drafts with valid content and Spam Score < 55."),
        ("Sequence Emails", kpis["saved_sequences"], "Drip sequence emails saved."),
        ("Draft Campaigns", kpis["draft_campaigns"], "Items currently in Draft status."),
    ]
    for row_start in (0, 5):
        cols = st.columns(5)
        for col, (lbl, val, tip) in zip(cols, kpi_items[row_start : row_start + 5]):
            with col:
                _render_kpi_card(lbl, val, tip)

    if not records:
        render_empty_state(
            "No Campaign Data Yet",
            "Generate an email in Email Generator, or load the clearly labelled Sample Demonstration Dataset below to preview all 12 interactive charts.",
        )
        if st.button("Load Sample Demonstration Dataset", type="primary"):
            st.session_state["use_sample_dashboard_data"] = True
            st.rerun()
        return

    # C. 12 Interactive Plotly Charts
    st.markdown("#### Visual Analytics (12 Real-Data Charts)")
    chart_data = prepare_dashboard_chart_data(records)
    df = chart_data["df"]
    accent = tokens["accent"]

    # Row 1: Line (Creation over time) + Donut (Campaign types)
    c1, c2 = st.columns(2)
    with c1:
        fig1 = px.line(chart_data["by_date"], x="date", y="count", markers=True, color_discrete_sequence=[accent])
        st.plotly_chart(_apply_plotly_theme(fig1, tokens, "1. Campaign Creation Over Time"), width="stretch")
    with c2:
        fig2 = px.pie(chart_data["by_type"], names="campaign_type", values="count", hole=0.45)
        st.plotly_chart(_apply_plotly_theme(fig2, tokens, "2. Campaign Type Distribution"), width="stretch")

    # Row 2: Bar (Tone) + Stacked Bar (Spam risk)
    c3, c4 = st.columns(2)
    with c3:
        fig3 = px.bar(chart_data["by_tone"], x="tone", y="count", color_discrete_sequence=[accent])
        st.plotly_chart(_apply_plotly_theme(fig3, tokens, "3. Email Tone Distribution"), width="stretch")
    with c4:
        fig4 = px.bar(
            chart_data["spam_stacked"],
            x="campaign_type",
            y="count",
            color="spam_risk_level",
            barmode="stack",
            color_discrete_map={"Low": "#16a34a", "Medium": "#eab308", "High": "#dc2626"},
        )
        st.plotly_chart(_apply_plotly_theme(fig4, tokens, "4. Spam-Risk Distribution by Type"), width="stretch")

    # Row 3: Histogram (Engagement) + Grouped Bar (A/B Comparison)
    c5, c6 = st.columns(2)
    with c5:
        fig5 = px.histogram(df, x="engagement_score", nbins=10, color_discrete_sequence=[accent])
        st.plotly_chart(_apply_plotly_theme(fig5, tokens, "5. Heuristic Engagement Distribution"), width="stretch")
    with c6:
        ab_comp = chart_data["ab_comp"]
        if ab_comp.empty:
            render_empty_state("6. A/B Variant Comparison", "Generate and save A/B tests to compare Variant A vs. Variant B.")
        else:
            ab_melt = ab_comp.melt(id_vars="variant", value_vars=["engagement_score", "spam_score"], var_name="metric", value_name="score")
            fig6 = px.bar(ab_melt, x="variant", y="score", color="metric", barmode="group")
            st.plotly_chart(_apply_plotly_theme(fig6, tokens, "6. A/B Variant Heuristic Comparison"), width="stretch")

    # Row 4: Weekday Heatmap + Sequence Funnel
    c7, c8 = st.columns(2)
    with c7:
        wd = chart_data["by_weekday"]
        fig7 = go.Figure(
            data=go.Heatmap(
                z=[wd["count"].tolist()],
                x=wd["weekday"].tolist(),
                y=["Activity"],
                colorscale="Blues",
                showscale=True,
            )
        )
        st.plotly_chart(_apply_plotly_theme(fig7, tokens, "7. Campaign Activity by Day"), width="stretch")
    with c8:
        seq_counts = chart_data["seq_counts"]
        if seq_counts.empty:
            render_empty_state("8. Email Sequence Progress", "Save multi-email sequence steps to view sequence progression.")
        else:
            fig8 = px.funnel(seq_counts, x="count", y="step", color_discrete_sequence=[accent])
            st.plotly_chart(_apply_plotly_theme(fig8, tokens, "8. Email Sequence Step Distribution"), width="stretch")

    # Row 5: Quality Trends + Status Donut
    c9, c10 = st.columns(2)
    with c9:
        qt = chart_data["quality_trend"].melt(
            id_vars="date", value_vars=["engagement_score", "spam_score"], var_name="metric", value_name="score"
        )
        fig9 = px.line(qt, x="date", y="score", color="metric", markers=True)
        st.plotly_chart(_apply_plotly_theme(fig9, tokens, "9. Campaign Quality Trends Over Time"), width="stretch")
    with c10:
        fig10 = px.pie(chart_data["by_status"], names="status", values="count", hole=0.5)
        st.plotly_chart(_apply_plotly_theme(fig10, tokens, "10. Campaign Status Distribution"), width="stretch")

    # Row 6: Top Subject Keywords + Monthly Area
    c11, c12 = st.columns(2)
    with c11:
        top_kw = chart_data["top_kw"]
        if top_kw.empty:
            render_empty_state("11. Top Subject Keywords", "Add more email subjects to extract keyword frequencies.")
        else:
            fig11 = px.bar(top_kw, x="count", y="keyword", orientation="h", color_discrete_sequence=[accent])
            st.plotly_chart(_apply_plotly_theme(fig11, tokens, "11. Most Frequent Subject Keywords"), width="stretch")
    with c12:
        fig12 = px.area(chart_data["by_month"], x="month", y="count", markers=True, color_discrete_sequence=[accent])
        st.plotly_chart(_apply_plotly_theme(fig12, tokens, "12. Campaign Generation by Month"), width="stretch")

    # D. Smart AI Insights & E. Recent Activity
    ins_col, act_col = st.columns(2)
    with ins_col:
        st.markdown("#### AI Insights (Heuristic & Observed)")
        for item in generate_smart_insights(records):
            st.markdown(f"- **[{item['category']}]** {item['insight']} *({item['type']})*")
    with act_col:
        st.markdown("#### Recent Activity")
        recent_df = df.sort_values("created_at", ascending=False).head(6)[
            ["product_name", "campaign_type", "tone", "status", "engagement_score", "spam_risk_level"]
        ]
        st.dataframe(recent_df, width="stretch", hide_index=True)
