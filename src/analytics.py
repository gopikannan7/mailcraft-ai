"""Pandas-powered campaign analytics for generated emails, A/B tests, and sequences."""

from typing import Any

import pandas as pd

from src.engagement_estimator import estimate_engagement
from src.nlp_engine import analyze_readability_and_length, preprocess_text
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
