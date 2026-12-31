"""Pandas-powered campaign analytics for generated emails, A/B tests, and sequences."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from src.engagement_estimator import estimate_engagement
from src.nlp_engine import analyze_readability_and_length, extract_keywords, preprocess_text
from src.spam_detector import analyze_spam_risk
from src.storage import load_history


def _normalize_campaign_record(record: dict[str, Any]) -> dict[str, Any]:
    """Extract uniform metrics from either a generated email or a history entry."""
    subject = preprocess_text(record.get("subject", ""))
    body = preprocess_text(record.get("body", ""))
    cta_raw = record.get("cta", "")
    cta_label = cta_raw.get("label", "") if isinstance(cta_raw, dict) else preprocess_text(cta_raw)

    spam_info = record.get("spam_analysis")
    if isinstance(spam_info, dict) and "score" in spam_info:
        spam_score = int(spam_info["score"])
        spam_risk = spam_info.get("risk_level", "Low")
    elif "spam_score" in record and "spam_risk_level" in record:
        spam_score = int(record["spam_score"])
        spam_risk = str(record["spam_risk_level"])
    else:
        computed_spam = analyze_spam_risk(subject=subject, body=body)
        spam_score = computed_spam["score"]
        spam_risk = computed_spam["risk_level"]

    eng_info = record.get("engagement_estimate")
    if isinstance(eng_info, dict) and "score" in eng_info:
        engagement_score = int(eng_info["score"])
        engagement_rating = eng_info.get("rating", "Moderate")
    elif "engagement_score" in record and "engagement_rating" in record:
        engagement_score = int(record["engagement_score"])
        engagement_rating = str(record["engagement_rating"])
    else:
        computed_eng = estimate_engagement(
            subject=subject, body=body, cta=cta_label, spam_score=spam_score
        )
        engagement_score = computed_eng["score"]
        engagement_rating = computed_eng["rating"]

    body_stats = analyze_readability_and_length(body)

    return {
        "campaign_type": str(record.get("campaign_type", "Unknown")),
        "tone": str(record.get("tone", "Unknown")),
        "subject_length": len(subject),
        "body_word_count": body_stats["word_count"],
        "body_char_count": len(body),
        "spam_score": spam_score,
        "spam_risk_level": spam_risk,
        "engagement_score": engagement_score,
        "engagement_rating": engagement_rating,
    }


def build_campaigns_dataframe(campaigns: list[dict[str, Any]] | None = None) -> pd.DataFrame:
    """Convert a list of generated emails or history records into a Pandas DataFrame."""
    records = load_history() if campaigns is None else campaigns
    if not records:
        return pd.DataFrame(columns=[
            "campaign_type",
            "tone",
            "subject_length",
            "body_word_count",
            "body_char_count",
            "spam_score",
            "spam_risk_level",
            "engagement_score",
            "engagement_rating",
        ])

    normalized_rows = [
        _normalize_campaign_record(item) for item in records if isinstance(item, dict)
    ]
    return pd.DataFrame(normalized_rows)


def analyze_campaigns(campaigns: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """
    Summarize generated campaigns using Pandas without fabricating real-world metrics.
    """
    df = build_campaigns_dataframe(campaigns)
    if df.empty:
        return {
            "total_emails": 0,
            "avg_subject_length": 0.0,
            "avg_body_word_count": 0.0,
            "avg_body_char_count": 0.0,
            "spam_risk_counts": {"Low": 0, "Medium": 0, "High": 0},
            "engagement_summary": {
                "average_score": 0.0,
                "min_score": 0,
                "max_score": 0,
                "rating_counts": {},
            },
            "tone_counts": {},
            "campaign_type_counts": {},
            "improvement_suggestions": ["Generate at least one email to view campaign analytics."],
            "note": "Metrics reflect heuristic drafting scores only, not real-world open or click rates.",
        }

    spam_counts_raw = df["spam_risk_level"].value_counts().to_dict()
    spam_risk_counts = {
        level: int(spam_counts_raw.get(level, 0)) for level in ("Low", "Medium", "High")
    }

    avg_subject_len = round(float(df["subject_length"].mean()), 2)
    avg_body_words = round(float(df["body_word_count"].mean()), 2)
    avg_body_chars = round(float(df["body_char_count"].mean()), 2)
    avg_eng = round(float(df["engagement_score"].mean()), 2)

    suggestions: list[str] = []
    if avg_subject_len > 60:
        suggestions.append("Average subject length exceeds 60 characters; consider tighter phrasing.")
    elif 0 < avg_subject_len < 30:
        suggestions.append("Average subject length is under 30 characters; add more context.")

    if avg_body_words < 50:
        suggestions.append("Average email body is under 50 words; consider adding clearer value details.")
    elif avg_body_words > 200:
        suggestions.append("Average email body exceeds 200 words; trim for quicker scanning.")

    if spam_risk_counts["Medium"] + spam_risk_counts["High"] > 0:
        suggestions.append("Some emails triggered Medium or High spam risk; review flagged phrases.")

    if avg_eng < 75:
        suggestions.append("Average heuristic engagement is below 75; strengthen personalization and CTAs.")

    if not suggestions:
        suggestions.append("Draft metrics are well-balanced across subject length, readability, and low spam risk.")

    return {
        "total_emails": int(len(df)),
        "avg_subject_length": avg_subject_len,
        "avg_body_word_count": avg_body_words,
        "avg_body_char_count": avg_body_chars,
        "spam_risk_counts": spam_risk_counts,
        "engagement_summary": {
            "average_score": avg_eng,
            "min_score": int(df["engagement_score"].min()),
            "max_score": int(df["engagement_score"].max()),
            "rating_counts": {
                str(k): int(v) for k, v in df["engagement_rating"].value_counts().to_dict().items()
            },
        },
        "tone_counts": {str(k): int(v) for k, v in df["tone"].value_counts().to_dict().items()},
        "campaign_type_counts": {
            str(k): int(v) for k, v in df["campaign_type"].value_counts().to_dict().items()
        },
        "improvement_suggestions": suggestions,
        "note": "Metrics reflect heuristic drafting scores only, not real-world open or click rates.",
    }


def compare_ab_variants_analytics(ab_result: dict[str, Any]) -> dict[str, Any]:
    """
    Compare Variant A and Variant B side-by-side using a Pandas DataFrame.
    """
    if not isinstance(ab_result, dict) or "variant_a" not in ab_result or "variant_b" not in ab_result:
        raise ValueError("ab_result must contain 'variant_a' and 'variant_b'.")

    rows = []
    for label, key in (("Variant A", "variant_a"), ("Variant B", "variant_b")):
        row = _normalize_campaign_record(ab_result[key])
        row["variant"] = label
        rows.append(row)

    df = pd.DataFrame(rows).set_index("variant")
    eng_delta = int(df.loc["Variant A", "engagement_score"] - df.loc["Variant B", "engagement_score"])
    spam_delta = int(df.loc["Variant A", "spam_score"] - df.loc["Variant B", "spam_score"])

    return {
        "variants": df.to_dict(orient="index"),
        "engagement_score_delta_a_minus_b": eng_delta,
        "spam_score_delta_a_minus_b": spam_delta,
        "note": (
            "Heuristic comparison only; actual campaign performance should be validated "
            "with a live A/B split test."
        ),
    }


def _enrich_records_df(campaigns: list[dict[str, Any]] | None = None) -> pd.DataFrame:
    """Build an enriched Pandas DataFrame with dates, statuses, kinds, and keywords."""
    records = load_history() if campaigns is None else campaigns
    if not records:
        return pd.DataFrame()

    rows: list[dict[str, Any]] = []
    now_iso = datetime.now(timezone.utc).isoformat()
    for item in records:
        if not isinstance(item, dict):
            continue
        base = _normalize_campaign_record(item)
        created_raw = str(item.get("created_at") or now_iso)
        try:
            dt = pd.to_datetime(created_raw, utc=True)
        except Exception:
            dt = pd.to_datetime(now_iso, utc=True)

        base.update({
            "id": str(item.get("id", "")),
            "product_name": str(item.get("product_name", "Untitled")),
            "subject": preprocess_text(item.get("subject", "")),
            "cta": preprocess_text(
                item.get("cta", {}).get("label", "")
                if isinstance(item.get("cta"), dict)
                else item.get("cta", "")
            ),
            "kind": str(item.get("kind", "single_email")),
            "status": str(item.get("status", "Draft")),
            "is_sample": bool(item.get("is_sample", False)),
            "created_at": dt,
            "date": dt.strftime("%Y-%m-%d"),
            "month": dt.strftime("%Y-%m"),
            "weekday": dt.strftime("%A"),
        })
        rows.append(base)

    return pd.DataFrame(rows)


def compute_dashboard_kpis(campaigns: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Compute the 10 dashboard KPI metrics from actual stored records."""
    df = _enrich_records_df(campaigns)
    if df.empty:
        return {
            "total_campaigns": 0,
            "total_emails_drafted": 0,
            "active_campaigns": 0,
            "completed_campaigns": 0,
            "avg_engagement_estimate": 0.0,
            "avg_spam_risk_score": 0.0,
            "total_ab_tests": 0,
            "successful_validation_checks": 0,
            "saved_sequences": 0,
            "draft_campaigns": 0,
        }

    total_emails = int(len(df))
    distinct_campaigns = int(df["product_name"].nunique())
    active_count = int(df["status"].isin(["Active", "Ready for Review", "Scheduled"]).sum())
    completed_count = int((df["status"] == "Completed").sum())
    draft_count = int((df["status"] == "Draft").sum())
    ab_count = int(df["kind"].str.startswith("ab_variant").sum())
    seq_count = int(df["kind"].str.startswith("sequence_step").sum())
    valid_checks = int(((df["subject_length"] > 0) & (df["body_word_count"] > 0) & (df["spam_score"] < 55)).sum())

    return {
        "total_campaigns": distinct_campaigns,
        "total_emails_drafted": total_emails,
        "active_campaigns": active_count,
        "completed_campaigns": completed_count,
        "avg_engagement_estimate": round(float(df["engagement_score"].mean()), 1),
        "avg_spam_risk_score": round(float(df["spam_score"].mean()), 1),
        "total_ab_tests": ab_count,
        "successful_validation_checks": valid_checks,
        "saved_sequences": seq_count,
        "draft_campaigns": draft_count,
    }


def generate_smart_insights(campaigns: list[dict[str, Any]] | None = None) -> list[dict[str, str]]:
    """Generate explainable AI Insights strictly from actual stored records."""
    df = _enrich_records_df(campaigns)
    if df.empty:
        return [
            {
                "category": "Getting Started",
                "insight": "No campaign history is stored yet. Draft an email or load the labelled sample dataset to unlock insights.",
                "type": "Heuristic Guidance",
            }
        ]

    insights: list[dict[str, str]] = []
    top_type = df["campaign_type"].mode().iloc[0]
    top_tone = df["tone"].mode().iloc[0]
    insights.append({
        "category": "Top Pattern",
        "insight": f"Most frequently used campaign type is '{top_type}' and writing tone is '{top_tone}'.",
        "type": "Observed Usage",
    })

    weak_subjects = df[(df["subject_length"] < 30) | (df["subject_length"] > 60)]
    if not weak_subjects.empty:
        insights.append({
            "category": "Subject-Line Opportunity",
            "insight": f"{len(weak_subjects)} draft(s) have subject lines outside the 30–60 character sweet spot.",
            "type": "Heuristic Recommendation",
        })

    risky = df[df["spam_risk_level"].isin(["Medium", "High"])]
    if not risky.empty:
        insights.append({
            "category": "Spam-Risk Alert",
            "insight": f"{len(risky)} draft(s) scored Medium or High spam risk; review trigger words before sending.",
            "type": "Heuristic Recommendation",
        })

    weak_cta = df[df["cta"].str.len() < 5]
    if not weak_cta.empty:
        insights.append({
            "category": "CTA Strength",
            "insight": f"{len(weak_cta)} draft(s) have missing or very short CTAs.",
            "type": "Heuristic Recommendation",
        })

    incomplete = df[df["status"] == "Draft"]
    if not incomplete.empty:
        insights.append({
            "category": "Incomplete Drafts",
            "insight": f"{len(incomplete)} campaign item(s) remain in 'Draft' status and are ready for review.",
            "type": "Workspace Status",
        })

    return insights


def prepare_dashboard_chart_data(campaigns: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Prepare structured Pandas datasets for all 12 dashboard Plotly charts."""
    df = _enrich_records_df(campaigns)
    if df.empty:
        return {"empty": True, "df": df}

    # 1. Creation over time
    by_date = df.groupby("date").size().reset_index(name="count").sort_values("date")
    # 2. Campaign type distribution
    by_type = df["campaign_type"].value_counts().reset_index()
    by_type.columns = ["campaign_type", "count"]
    # 3. Tone distribution
    by_tone = df["tone"].value_counts().reset_index()
    by_tone.columns = ["tone", "count"]
    # 4. Spam risk by campaign type (stacked bar)
    spam_stacked = df.groupby(["campaign_type", "spam_risk_level"]).size().reset_index(name="count")
    # 5. Engagement scores
    # 6. A/B variant comparison
    ab_df = df[df["kind"].str.startswith("ab_variant")].copy()
    if not ab_df.empty:
        ab_df["variant"] = ab_df["kind"].map(
            {"ab_variant_a": "Variant A", "ab_variant_b": "Variant B"}
        ).fillna(ab_df["kind"])
        ab_comp = ab_df.groupby("variant")[["engagement_score", "spam_score"]].mean().reset_index()
    else:
        ab_comp = pd.DataFrame(columns=["variant", "engagement_score", "spam_score"])

    # 7. Weekday activity heatmap
    weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    by_weekday = df["weekday"].value_counts().reindex(weekdays, fill_value=0).reset_index()
    by_weekday.columns = ["weekday", "count"]

    # 8. Sequence status / stages
    seq_df = df[df["kind"].str.startswith("sequence_step")].copy()
    if not seq_df.empty:
        seq_counts = seq_df["kind"].value_counts().sort_index().reset_index()
        seq_counts.columns = ["step", "count"]
    else:
        seq_counts = pd.DataFrame(columns=["step", "count"])

    # 9. Quality trends over time
    quality_trend = (
        df.groupby("date")[["engagement_score", "spam_score"]]
        .mean()
        .reset_index()
        .sort_values("date")
    )

    # 10. Status distribution
    by_status = df["status"].value_counts().reset_index()
    by_status.columns = ["status", "count"]

    # 11. Top subject keywords
    kw_counter: Counter[str] = Counter()
    for subj in df["subject"]:
        for kw in extract_keywords(subj, top_n=4):
            kw_counter[kw] += 1
    top_kw_df = pd.DataFrame(kw_counter.most_common(8), columns=["keyword", "count"])

    # 12. Monthly area chart
    by_month = df.groupby("month").size().reset_index(name="count").sort_values("month")

    return {
        "empty": False,
        "df": df,
        "by_date": by_date,
        "by_type": by_type,
        "by_tone": by_tone,
        "spam_stacked": spam_stacked,
        "ab_comp": ab_comp,
        "by_weekday": by_weekday,
        "seq_counts": seq_counts,
        "quality_trend": quality_trend,
        "by_status": by_status,
        "top_kw": top_kw_df,
        "by_month": by_month,
    }


def create_sample_demo_dataset() -> list[dict[str, Any]]:
    """Create a clearly labelled sample demonstration dataset for dashboard preview."""
    now = datetime.now(timezone.utc)
    samples = [
        ("Welcome", "Friendly", "ab_variant_a", "Completed", "[Sample] PulseCRM", "Welcome to PulseCRM — get started in minutes", "Start Onboarding", 88, "Low", 0, 12),
        ("Welcome", "Friendly", "ab_variant_b", "Completed", "[Sample] PulseCRM", "Ready to simplify your team follow-ups?", "Explore Setup", 92, "Low", 0, 10),
        ("Product Launch", "Professional", "single_email", "Active", "[Sample] CloudFlow", "Introducing CloudFlow: Built for B2B teams", "See CloudFlow Live", 94, "Low", 0, 9),
        ("Promotion", "Persuasive", "ab_variant_a", "Ready for Review", "[Sample] CloudFlow", "Unlock 20% off CloudFlow annual plans", "Claim Offer", 76, "Medium", 28, 7),
        ("Promotion", "Urgent", "ab_variant_b", "Draft", "[Sample] CloudFlow", "Limited time: Act now on CloudFlow", "Buy Now", 52, "High", 62, 6),
        ("Newsletter", "Informative", "single_email", "Completed", "[Sample] DataDigest", "DataDigest: Weekly insights on workflow automation", "Read Digest", 90, "Low", 0, 5),
        ("Follow-up", "Professional", "sequence_step_1", "Active", "[Sample] PulseCRM", "Quick follow-up on your PulseCRM trial", "Book a Demo", 86, "Low", 0, 4),
        ("Follow-up", "Friendly", "sequence_step_2", "Active", "[Sample] PulseCRM", "Value & Benefits: PulseCRM for B2B teams", "View Case Study", 89, "Low", 0, 3),
        ("Follow-up", "Persuasive", "sequence_step_3", "Scheduled", "[Sample] PulseCRM", "Next steps with PulseCRM onboarding", "Schedule Call", 84, "Low", 10, 2),
        ("Re-engagement", "Enthusiastic", "single_email", "Draft", "[Sample] MailCraft", "See what is new in MailCraft this month!", "Return to Workspace", 81, "Low", 0, 1),
    ]
    records: list[dict[str, Any]] = []
    for idx, (ctype, tone, kind, status, prod, subj, cta, eng, risk, spam_s, days_ago) in enumerate(samples):
        ts = (now - timedelta(days=days_ago)).isoformat()
        records.append({
            "id": f"sample_{idx + 1:02d}",
            "kind": kind,
            "status": status,
            "is_sample": True,
            "campaign_type": ctype,
            "tone": tone,
            "audience_type": "B2B",
            "product_name": prod,
            "subject": subj,
            "body": (
                f"Hello team, {prod} helps B2B organizations streamline daily workflows, "
                "improve team visibility, and keep customer follow-ups organized in one workspace."
            ),
            "cta": cta,
            "spam_score": spam_s,
            "spam_risk_level": risk,
            "engagement_score": eng,
            "engagement_rating": "High" if eng >= 75 else "Moderate",
            "created_at": ts,
        })
    return records
