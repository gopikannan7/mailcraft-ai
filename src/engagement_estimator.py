"""Explainable heuristic engagement estimator for marketing emails."""

from typing import Any

from src.config import IDEAL_SUBJECT_MAX, IDEAL_SUBJECT_MIN
from src.nlp_engine import analyze_readability_and_length, preprocess_text
from src.spam_detector import analyze_spam_risk


def estimate_engagement(
    subject: Any = "",
    body: Any = "",
    cta: Any = "",
    recipient_name: Any = "",
    spam_score: int | None = None,
) -> dict[str, Any]:
    """
    Calculate an explainable heuristic engagement score (0-100) and rating.

    Evaluates subject-line length, personalization, CTA presence, readability,
    body length, and spam-risk penalty.
    """
    clean_subject = preprocess_text(subject)
    clean_body = preprocess_text(body)
    clean_cta = preprocess_text(cta)
    clean_recipient = preprocess_text(recipient_name)

    if not clean_subject and not clean_body and not clean_cta:
        return {
            "score": 0,
            "rating": "Needs Improvement",
            "factors": [
                {"factor": "Content", "points": 0, "max_points": 100, "detail": "No email content provided."}
            ],
            "tips": ["Add a subject line, email body, and clear CTA to evaluate engagement."],
            "note": (
                "Heuristic estimate for guidance only; not a prediction based on "
                "real campaign data."
            ),
        }

    factors: list[dict[str, Any]] = []
    tips: list[str] = []

    # 1. Subject-line quality (max 25 pts: up to 20 for length + up to 5 for clarity/personalization)
    subj_len = len(clean_subject)
    if IDEAL_SUBJECT_MIN <= subj_len <= IDEAL_SUBJECT_MAX:
        len_sub_pts = 20
        subj_detail = f"Ideal length ({subj_len} chars)."
    elif 20 <= subj_len < IDEAL_SUBJECT_MIN or IDEAL_SUBJECT_MAX < subj_len <= 75:
        len_sub_pts = 17
        subj_detail = f"Good length ({subj_len} chars); ideal is {IDEAL_SUBJECT_MIN}-{IDEAL_SUBJECT_MAX}."
        tips.append(f"Adjust subject line length toward {IDEAL_SUBJECT_MIN}-{IDEAL_SUBJECT_MAX} characters.")
    elif 10 <= subj_len < 20 or 75 < subj_len <= 95:
        len_sub_pts = 12
        subj_detail = f"Acceptable length ({subj_len} chars); aim for {IDEAL_SUBJECT_MIN}-{IDEAL_SUBJECT_MAX}."
        tips.append(f"Adjust subject line length toward {IDEAL_SUBJECT_MIN}-{IDEAL_SUBJECT_MAX} characters.")
    elif subj_len > 0:
        len_sub_pts = 6
        subj_detail = f"Suboptimal length ({subj_len} chars)."
        tips.append(f"Rewrite subject line to stay within {IDEAL_SUBJECT_MIN}-{IDEAL_SUBJECT_MAX} characters.")
    else:
        len_sub_pts = 0
        subj_detail = "Missing subject line."
        tips.append("Add a clear, concise subject line.")

    clarity_pts = 0
    if subj_len > 0:
        if clean_recipient and clean_recipient.lower() in clean_subject.lower():
            clarity_pts = 5
            subj_detail += " Personalized subject."
        elif any(ch in clean_subject for ch in ("?", ":", "—", "-")):
            clarity_pts = 3
            subj_detail += " Clear hook/structure."
        elif len(clean_subject.split()) >= 4:
            clarity_pts = 2

    subj_pts = min(25, len_sub_pts + clarity_pts)
    factors.append({"factor": "Subject Line", "points": subj_pts, "max_points": 25, "detail": subj_detail})

    # 2. Personalization (max 15 pts)
    if clean_recipient:
        pers_pts = 15
        pers_detail = f"Personalized for '{clean_recipient}'."
    elif any(token in clean_body.lower() for token in ("hi ", "hello ", "dear ", "hey ")):
        pers_pts = 8
        pers_detail = "Includes a greeting, though no recipient name is set."
        tips.append("Add a recipient name for stronger personalization.")
    else:
        pers_pts = 0
        pers_detail = "No personalization detected."
        tips.append("Include a personalized greeting or recipient name.")
    factors.append({"factor": "Personalization", "points": pers_pts, "max_points": 15, "detail": pers_detail})

    # 3. CTA presence (max 20 pts)
    if len(clean_cta) >= 5:
        cta_pts = 20
        cta_detail = "Clear call-to-action provided."
    elif clean_cta:
        cta_pts = 10
        cta_detail = "CTA is very short; consider making it more specific."
        tips.append("Use a descriptive, action-oriented CTA.")
    else:
        cta_pts = 0
        cta_detail = "No CTA provided."
        tips.append("Add a clear call-to-action telling the reader what to do next.")
    factors.append({"factor": "Call to Action", "points": cta_pts, "max_points": 20, "detail": cta_detail})

    # 4. Readability & 5. Length (max 20 pts each)
    readability = analyze_readability_and_length(clean_body)
    level = readability["readability_level"]
    word_count = readability["word_count"]

    if level in ("Easy", "Moderate"):
        read_pts = 20
        read_detail = f"{level} readability (avg {readability['avg_words_per_sentence']} words/sentence)."
    elif level == "Dense":
        read_pts = 10
        read_detail = f"Dense sentences (avg {readability['avg_words_per_sentence']} words/sentence)."
        tips.append("Break long sentences into shorter, scannable lines.")
    else:
        read_pts = 0
        read_detail = "Email body is empty."
    factors.append({"factor": "Readability", "points": read_pts, "max_points": 20, "detail": read_detail})

    if 50 <= word_count <= 200:
        len_pts = 20
        len_detail = f"Concise marketing length ({word_count} words)."
    elif 25 <= word_count < 50 or 200 < word_count <= 300:
        len_pts = 12
        len_detail = f"Moderate length ({word_count} words); ideal is 50-200 words."
        tips.append("Aim for 50-200 words in the email body for quick scanning.")
    elif word_count > 0:
        len_pts = 6
        len_detail = f"Length outside typical range ({word_count} words)."
        tips.append("Trim or expand the body toward 50-200 words.")
    else:
        len_pts = 0
        len_detail = "No body text."
        tips.append("Write an email body explaining your value proposition.")
    factors.append({"factor": "Email Length", "points": len_pts, "max_points": 20, "detail": len_detail})

    # 6. Spam penalty
    effective_spam = (
        int(spam_score)
        if spam_score is not None
        else analyze_spam_risk(clean_subject, clean_body)["score"]
    )
    penalty = round(max(0, min(effective_spam, 100)) * 0.25)
    if penalty > 0:
        tips.append("Reduce spam trigger words to improve engagement potential.")
    factors.append({
        "factor": "Spam Risk Penalty",
        "points": -penalty,
        "max_points": 0,
        "detail": f"Deducted {penalty} pts based on spam score ({effective_spam}/100).",
    })

    total_score = max(0, min(100, subj_pts + pers_pts + cta_pts + read_pts + len_pts - penalty))

    if total_score >= 75:
        rating = "High"
    elif total_score >= 45:
        rating = "Moderate"
    else:
        rating = "Needs Improvement"

    return {
        "score": total_score,
        "rating": rating,
        "factors": factors,
        "tips": tips,
        "note": (
            "Heuristic estimate for guidance only; not a prediction based on "
            "real campaign data."
        ),
    }
