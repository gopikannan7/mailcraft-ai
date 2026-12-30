"""Rule-based spam word and formatting risk detector using data/spam_words.json."""

import re
from typing import Any

from src.config import SPAM_WORDS_FILE
from src.nlp_engine import preprocess_text
from src.storage import read_json

DEFAULT_SPAM_DATA = {"categories": {}, "replacements": {}}


def load_spam_words() -> dict[str, Any]:
    """Load spam categories and safer replacement suggestions from JSON."""
    data = read_json(SPAM_WORDS_FILE, default=DEFAULT_SPAM_DATA, create_if_missing=False)
    if not isinstance(data, dict):
        return dict(DEFAULT_SPAM_DATA)
    return {
        "categories": data.get("categories", {}) if isinstance(data.get("categories"), dict) else {},
        "replacements": data.get("replacements", {}) if isinstance(data.get("replacements"), dict) else {},
    }


def analyze_spam_risk(
    subject: Any = "",
    body: Any = "",
    spam_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Analyze email subject and body for spam trigger words and risky formatting.

    Returns a transparent score (0-100), risk level (Low/Medium/High), matched
    terms with categories, and safer replacement suggestions.
    """
    data = spam_data if isinstance(spam_data, dict) else load_spam_words()
    categories = data.get("categories", {})
    replacements = data.get("replacements", {})

    clean_subject = preprocess_text(subject)
    clean_body = preprocess_text(body)
    combined_text = f"{clean_subject} {clean_body}".strip()

    if not combined_text:
        return {
            "score": 0,
            "risk_level": "Low",
            "matched_terms": [],
            "categories_triggered": [],
            "formatting_flags": [],
            "suggestions": [],
            "disclaimer": (
                "This is a heuristic check against common trigger words and does not "
                "guarantee inbox delivery or cover every spam filter."
            ),
        }

    lowered = combined_text.lower()
    matched_terms: list[dict[str, Any]] = []
    seen_terms: set[str] = set()
    score = 0

    # Match single words and multi-word phrases using word boundaries
    for category_name, cat_info in categories.items():
        if not isinstance(cat_info, dict):
            continue
        weight = int(cat_info.get("weight", 10))
        words = cat_info.get("words", [])
        if not isinstance(words, list):
            continue

        for term in words:
            term_clean = str(term).strip().lower()
            if not term_clean or term_clean in seen_terms:
                continue
            pattern = r"\b" + re.escape(term_clean) + r"\b"
            if re.search(pattern, lowered):
                seen_terms.add(term_clean)
                matched_terms.append({
                    "term": term_clean,
                    "category": category_name,
                    "weight": weight,
                })
                score += weight

    # Check common formatting signals that trigger spam filters
    formatting_flags: list[str] = []
    exclamation_count = combined_text.count("!")
    if exclamation_count >= 3:
        formatting_flags.append(f"Excessive exclamation marks ({exclamation_count} found).")
        score += 10

    raw_words = re.findall(r"\b[A-Za-z]{3,}\b", combined_text)
    if raw_words:
        caps_words = [w for w in raw_words if w.isupper()]
        if len(caps_words) / len(raw_words) >= 0.2:
            formatting_flags.append("High proportion of ALL-CAPS words.")
            score += 15

    url_count = len(re.findall(r"https?://\S+", combined_text))
    if url_count > 3:
        formatting_flags.append(f"Too many links ({url_count} URLs found).")
        score += 10

    score = min(score, 100)

    if score >= 55:
        risk_level = "High"
    elif score >= 25:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    suggestions: list[str] = []
    for item in matched_terms:
        term = item["term"]
        if term in replacements:
            suggestions.append(f"Replace '{term}' with '{replacements[term]}'.")
        else:
            suggestions.append(f"Consider rephrasing '{term}' ({item['category']}).")
    suggestions.extend(formatting_flags)

    categories_triggered = sorted({item["category"] for item in matched_terms})

    return {
        "score": score,
        "risk_level": risk_level,
        "matched_terms": matched_terms,
        "categories_triggered": categories_triggered,
        "formatting_flags": formatting_flags,
        "suggestions": suggestions,
        "disclaimer": (
            "This is a heuristic check against common trigger words and does not "
            "guarantee inbox delivery or cover every spam filter."
        ),
    }
