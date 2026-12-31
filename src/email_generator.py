"""Email, A/B variant, and multi-email sequence generation engine."""

from pathlib import Path
import re
from typing import Any

from src.config import HISTORY_FILE, MAX_SUBJECT_LENGTH, TEMPLATES_FILE
from src.engagement_estimator import estimate_engagement
from src.nlp_engine import extract_keywords, preprocess_text
from src.send_time_advisor import recommend_send_time
from src.spam_detector import analyze_spam_risk
from src.storage import append_history_entry, read_json
from src.validators import sanitize_text, validate_campaign_input

# Map friendly/verbose campaign type labels to canonical keys in templates.json
CAMPAIGN_TYPE_ALIASES = {
    "welcome email": "Welcome",
    "welcome": "Welcome",
    "promotional email": "Promotion",
    "promotion": "Promotion",
    "newsletter": "Newsletter",
    "follow-up email": "Follow-up",
    "follow-up": "Follow-up",
    "followup": "Follow-up",
    "re-engagement email": "Re-engagement",
    "re-engagement": "Re-engagement",
    "reengagement": "Re-engagement",
    "product launch": "Product Launch",
}


def load_templates() -> dict[str, Any]:
    """Load email templates and sequence blueprints from data/templates.json."""
    data = read_json(TEMPLATES_FILE, default={}, create_if_missing=False)
    return data if isinstance(data, dict) else {}


def normalize_campaign_type(campaign_type: Any) -> str:
    """Normalize campaign type aliases (e.g. 'Welcome email' -> 'Welcome')."""
    cleaned = sanitize_text(campaign_type)
    if not cleaned:
        return "Product Launch"
    return CAMPAIGN_TYPE_ALIASES.get(cleaned.lower(), cleaned)


def _prepare_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize aliases and validate campaign input via Phase 1 validators."""
    if not isinstance(payload, dict):
        return validate_campaign_input(payload)
    normalized = dict(payload)
    if "campaign_type" in normalized and normalized["campaign_type"] is not None:
        normalized["campaign_type"] = normalize_campaign_type(normalized["campaign_type"])
    return validate_campaign_input(normalized)


# Common action verbs that should not be inserted alone into noun-phrase slots
_ACTION_VERBS = frozenset({
    "automate", "boost", "build", "connect", "create", "deliver", "drive",
    "get", "grow", "handle", "help", "improve", "increase", "keep", "launch",
    "make", "manage", "organize", "reduce", "run", "save", "send", "share",
    "simplify", "stay", "streamline", "track", "try", "use",
})


# Determiners, quantifiers, and connectors excluded from extracted topic phrases
_TOPIC_STOP_WORDS = frozenset({
    "all", "and", "any", "best", "every", "first", "for", "from", "into",
    "last", "many", "more", "most", "new", "one", "our", "per", "some",
    "that", "the", "their", "this", "three", "two", "via", "with", "your",
})


def _extract_topic_phrase(description: str) -> str:
    """
    Extract a grammatically natural noun/topic phrase from the campaign description.

    Uses a sliding window over words (including hyphenated terms) and skips
    isolated action verbs and generic quantifiers like 'one'.
    """
    clean = sanitize_text(description)
    if not clean:
        return "your key workflows"

    tokens = re.findall(r"[a-z]{3,}(?:-[a-z]+)?", clean.lower())
    for idx in range(len(tokens) - 1):
        w1, w2 = tokens[idx], tokens[idx + 1]
        if (
            w1 not in _ACTION_VERBS
            and w2 not in _ACTION_VERBS
            and w1 not in _TOPIC_STOP_WORDS
            and w2 not in _TOPIC_STOP_WORDS
        ):
            return f"{w1} {w2}"

    # Fall back to single non-verb, non-quantifier keywords from the NLP engine
    keywords = extract_keywords(clean, top_n=8)
    for kw in keywords:
        if kw not in _ACTION_VERBS and kw not in _TOPIC_STOP_WORDS:
            return kw

    return "your key workflows"


def _build_context(cleaned: dict[str, Any]) -> dict[str, str]:
    """Build placeholder formatting context from validated campaign fields."""
    primary_keyword = _extract_topic_phrase(cleaned["description"])
    offer = cleaned.get("offer_details", "")
    offer_short = offer[:40] + "..." if len(offer) > 40 else (offer or "special access")
    recipient_name = cleaned.get("recipient_name", "")

    return {
        "product_name": cleaned["product_name"],
        "description": cleaned["description"],
        "audience_label": cleaned["audience_type"],
        "keyword": primary_keyword,
        "recipient_name": recipient_name,
        "recipient_company": cleaned.get("recipient_company", ""),
        "offer_details": offer,
        "offer_short": offer_short,
        "personal_prefix": f"{recipient_name}, " if recipient_name else "",
        "personal_suffix": f", {recipient_name}" if recipient_name else "",
    }


def _apply_tone_to_subject(subject: str, tone: str) -> str:
    """Lightly adapt a subject line to match the selected tone without spam triggers."""
    clean = sanitize_text(subject)
    if tone == "Informative" and not clean.lower().startswith(("guide:", "update:", "inside")):
        candidate = f"Update: {clean}"
    elif tone == "Enthusiastic" and not clean.endswith(("!", "?")):
        candidate = f"{clean}!"
    else:
        candidate = clean

    if len(candidate) > MAX_SUBJECT_LENGTH:
        candidate = candidate[: MAX_SUBJECT_LENGTH - 3].rstrip() + "..."
    return candidate


def generate_subject_lines(
    cleaned: dict[str, Any],
    templates: dict[str, Any] | None = None,
    count: int = 3,
) -> list[str]:
    """
    Generate multiple distinct subject line options tailored to campaign, audience, and tone.
    """
    tpl = templates if isinstance(templates, dict) else load_templates()
    ctx = _build_context(cleaned)
    campaign_type = cleaned["campaign_type"]
    tone = cleaned["tone"]

    raw_templates = tpl.get("subjects", {}).get(campaign_type, [])
    if not raw_templates:
        raw_templates = [
            "Introducing {product_name} for {audience_label}",
            "{personal_prefix}How {product_name} helps with {keyword}",
            "A quick update on {product_name}",
        ]

    options: list[str] = []
    seen: set[str] = set()
    for pattern in raw_templates:
        formatted = _apply_tone_to_subject(pattern.format(**ctx), tone)
        key = formatted.lower()
        if key not in seen:
            seen.add(key)
            options.append(formatted)
        if len(options) >= count:
            break

    return options


def generate_greeting(
    tone: str,
    recipient_name: str = "",
    recipient_company: str = "",
    audience_type: str = "",
    templates: dict[str, Any] | None = None,
) -> str:
    """Generate a personalized greeting with safe fallbacks when name is missing."""
    tpl = templates if isinstance(templates, dict) else load_templates()
    greeting_map = tpl.get("greetings", {}).get(tone) or tpl.get("greetings", {}).get(
        "Professional", {}
    )

    name = sanitize_text(recipient_name)
    company = sanitize_text(recipient_company)
    audience = sanitize_text(audience_type)

    if name and company:
        template = greeting_map.get("named_company", "Hi {recipient_name} at {recipient_company},")
        return template.format(recipient_name=name, recipient_company=company)
    if name:
        template = greeting_map.get("named", "Hi {recipient_name},")
        return template.format(recipient_name=name)
    if audience:
        return f"Hello {audience} team," if tone in ("Professional", "Informative") else f"Hi {audience} community,"
    return greeting_map.get("generic", "Hello,")


def generate_body(
    cleaned: dict[str, Any],
    approach: str = "standard",
    templates: dict[str, Any] | None = None,
) -> str:
    """
    Generate a coherent email body adapted to campaign type, tone, and A/B approach.
    """
    tpl = templates if isinstance(templates, dict) else load_templates()
    ctx = _build_context(cleaned)
    campaign_type = cleaned["campaign_type"]
    tone = cleaned["tone"]

    body_tpl = tpl.get("bodies", {}).get(campaign_type, {})
    opening = body_tpl.get(
        "opening",
        "We're sharing {product_name}, built for {audience_label} teams focused on {keyword}.",
    ).format(**ctx)
    value_prop = body_tpl.get("value_prop", "{description}").format(**ctx)
    closing = body_tpl.get(
        "closing",
        "Take a look at how {product_name} can support your goals.",
    ).format(**ctx)

    paragraphs: list[str] = []

    if approach == "alternative":
        # Variant B opens with a question/problem hook and concise outcome framing
        alt_hook = (
            f"Looking for a more reliable way to handle {ctx['keyword']} for your "
            f"{ctx['audience_label']} goals?"
        )
        paragraphs.append(alt_hook)
        paragraphs.append(f"With {ctx['product_name']}: {value_prop}")
    else:
        paragraphs.append(opening)
        paragraphs.append(value_prop)

    if cleaned.get("offer_details"):
        offer_block = body_tpl.get(
            "offer_block",
            "Current offer: {offer_details}.",
        ).format(**ctx)
        paragraphs.append(offer_block)

    # Apply subtle, consistent tone framing without inventing unsupported claims
    if tone == "Informative":
        paragraphs[-1] = f"Key takeaway: {paragraphs[-1]}"
    elif tone == "Enthusiastic":
        paragraphs.append("We'd love for you to try it out and share your feedback!")
    elif tone == "Persuasive":
        paragraphs.append(
            f"See how {ctx['product_name']} helps you move faster on {ctx['keyword']}."
        )

    paragraphs.append(closing)
    return "\n\n".join(paragraphs)


def generate_cta(
    campaign_type: str,
    tone: str,
    product_name: str,
    cta_url: str = "",
    templates: dict[str, Any] | None = None,
    variant_index: int = 0,
) -> dict[str, str]:
    """Generate a campaign-aligned call-to-action with optional destination URL."""
    tpl = templates if isinstance(templates, dict) else load_templates()
    cta_list = tpl.get("ctas", {}).get(campaign_type) or ["Explore {product_name}"]
    raw_label = cta_list[variant_index % len(cta_list)]
    label = raw_label.format(product_name=sanitize_text(product_name))

    tone_mod = tpl.get("tone_modifiers", {}).get(tone, {})
    prefix = tone_mod.get("cta_prefix", "Next step:")
    url = sanitize_text(cta_url)

    formatted = f"{prefix} {label} ({url})" if url else f"{prefix} {label}"
    return {
        "label": label,
        "url": url,
        "formatted": formatted,
    }


def generate_signature(
    tone: str,
    sender_name: str = "",
    sender_title: str = "",
    sender_company: str = "",
    sender_email: str = "",
    templates: dict[str, Any] | None = None,
) -> str:
    """Build a clean email signature, omitting missing optional fields gracefully."""
    tpl = templates if isinstance(templates, dict) else load_templates()
    sign_off = tpl.get("tone_modifiers", {}).get(tone, {}).get("sign_off", "Best regards,")

    lines = [sign_off]
    name = sanitize_text(sender_name)
    title = sanitize_text(sender_title)
    company = sanitize_text(sender_company)
    email = sanitize_text(sender_email)

    if name:
        lines.append(name)
    if title and company:
        lines.append(f"{title}, {company}")
    elif title:
        lines.append(title)
    elif company:
        lines.append(company)
    if email:
        lines.append(email)

    if len(lines) == 1:
        lines.append("The Marketing Team")

    return "\n".join(lines)


def _assemble_email_text(
    subject: str,
    greeting: str,
    body: str,
    cta_formatted: str,
    signature: str,
) -> str:
    """Combine all email sections into a single readable plain-text email."""
    return (
        f"Subject: {subject}\n\n"
        f"{greeting}\n\n"
        f"{body}\n\n"
        f"{cta_formatted}\n\n"
        f"{signature}"
    )


def generate_email(
    payload: dict[str, Any],
    subject_index: int = 0,
    approach: str = "standard",
    save_to_history: bool = False,
    history_file: Path | str = HISTORY_FILE,
) -> dict[str, Any]:
    """
    Generate a complete structured marketing email with spam, engagement, and send-time insights.
    """
    cleaned = _prepare_payload(payload)
    templates = load_templates()

    subject_options = generate_subject_lines(cleaned, templates=templates, count=4)
    subject = subject_options[subject_index % len(subject_options)]
    greeting = generate_greeting(
        tone=cleaned["tone"],
        recipient_name=cleaned.get("recipient_name", ""),
        recipient_company=cleaned.get("recipient_company", ""),
        audience_type=cleaned["audience_type"],
        templates=templates,
    )
    body = generate_body(cleaned, approach=approach, templates=templates)
    cta = generate_cta(
        campaign_type=cleaned["campaign_type"],
        tone=cleaned["tone"],
        product_name=cleaned["product_name"],
        cta_url=cleaned.get("cta_url", ""),
        templates=templates,
        variant_index=0 if approach == "standard" else 1,
    )
    signature = generate_signature(
        tone=cleaned["tone"],
        sender_name=cleaned.get("sender_name", ""),
        sender_title=cleaned.get("sender_title", ""),
        sender_company=cleaned.get("sender_company", ""),
        sender_email=cleaned.get("sender_email", ""),
        templates=templates,
    )

    complete_email = _assemble_email_text(
        subject=subject,
        greeting=greeting,
        body=body,
        cta_formatted=cta["formatted"],
        signature=signature,
    )

    spam_analysis = analyze_spam_risk(subject=subject, body=body)
    engagement = estimate_engagement(
        subject=subject,
        body=body,
        cta=cta["label"],
        recipient_name=cleaned.get("recipient_name", ""),
        spam_score=spam_analysis["score"],
    )
    send_time = recommend_send_time(
        audience_type=cleaned["audience_type"],
        campaign_type=cleaned["campaign_type"],
    )

    result = {
        "campaign_type": cleaned["campaign_type"],
        "tone": cleaned["tone"],
        "audience_type": cleaned["audience_type"],
        "product_name": cleaned["product_name"],
        "subject": subject,
        "subject_options": subject_options,
        "greeting": greeting,
        "body": body,
        "cta": cta,
        "signature": signature,
        "complete_email": complete_email,
        "spam_analysis": spam_analysis,
        "engagement_estimate": engagement,
        "send_time_recommendation": send_time,
    }

    if save_to_history:
        append_history_entry(
            {
                "kind": "single_email",
                "campaign_type": cleaned["campaign_type"],
                "tone": cleaned["tone"],
                "audience_type": cleaned["audience_type"],
                "product_name": cleaned["product_name"],
                "subject": subject,
                "body": body,
                "cta": cta["label"],
                "spam_score": spam_analysis["score"],
                "spam_risk_level": spam_analysis["risk_level"],
                "engagement_score": engagement["score"],
                "engagement_rating": engagement["rating"],
            },
            file_path=history_file,
        )

    return result


def generate_ab_variants(
    payload: dict[str, Any],
    save_to_history: bool = False,
    history_file: Path | str = HISTORY_FILE,
) -> dict[str, Any]:
    """
    Generate two meaningfully different A/B email variants and compare their heuristic scores.
    """
    variant_a = generate_email(payload, subject_index=0, approach="standard", save_to_history=False)
    variant_b = generate_email(payload, subject_index=1, approach="alternative", save_to_history=False)

    differences = [
        f"Subject A ('{variant_a['subject']}') vs Subject B ('{variant_b['subject']}').",
        "Body A uses a direct campaign opening, while Body B opens with a question hook.",
        f"CTA A ('{variant_a['cta']['label']}') vs CTA B ('{variant_b['cta']['label']}').",
    ]

    result = {
        "variant_a": variant_a,
        "variant_b": variant_b,
        "differences": differences,
        "comparison_note": (
            "All scores are heuristic estimates for drafting comparison only, not real "
            "campaign results. Run an actual split test with your audience to determine a winner."
        ),
    }

    if save_to_history:
        for label, var in (("A", variant_a), ("B", variant_b)):
            append_history_entry(
                {
                    "kind": f"ab_variant_{label.lower()}",
                    "campaign_type": var["campaign_type"],
                    "tone": var["tone"],
                    "audience_type": var["audience_type"],
                    "product_name": var["product_name"],
                    "subject": var["subject"],
                    "body": var["body"],
                    "cta": var["cta"]["label"],
                    "spam_score": var["spam_analysis"]["score"],
                    "spam_risk_level": var["spam_analysis"]["risk_level"],
                    "engagement_score": var["engagement_estimate"]["score"],
                    "engagement_rating": var["engagement_estimate"]["rating"],
                },
                file_path=history_file,
            )

    return result


def generate_sequence(
    payload: dict[str, Any],
    save_to_history: bool = False,
    history_file: Path | str = HISTORY_FILE,
) -> dict[str, Any]:
    """
    Generate a multi-email drip sequence using sequence_blueprints from templates.json.
    """
    cleaned = _prepare_payload(payload)
    seq_length = int(cleaned.get("sequence_length", 3))
    templates = load_templates()
    ctx = _build_context(cleaned)

    blueprints = templates.get("sequence_blueprints", [])
    if not blueprints:
        blueprints = [
            {"step": i + 1, "day_offset": i * 2, "stage": f"Touchpoint {i + 1}", "goal": "Follow up on {product_name}."}
            for i in range(seq_length)
        ]

    selected_steps = blueprints[:seq_length]
    subject_pool = generate_subject_lines(cleaned, templates=templates, count=max(seq_length, 4))
    greeting = generate_greeting(
        tone=cleaned["tone"],
        recipient_name=cleaned.get("recipient_name", ""),
        recipient_company=cleaned.get("recipient_company", ""),
        audience_type=cleaned["audience_type"],
        templates=templates,
    )
    signature = generate_signature(
        tone=cleaned["tone"],
        sender_name=cleaned.get("sender_name", ""),
        sender_title=cleaned.get("sender_title", ""),
        sender_company=cleaned.get("sender_company", ""),
        sender_email=cleaned.get("sender_email", ""),
        templates=templates,
    )

    emails: list[dict[str, Any]] = []
    prev_day = 0

    for idx, step_info in enumerate(selected_steps):
        position = idx + 1
        day_offset = int(step_info.get("day_offset", idx * 2))
        delay_days = 0 if idx == 0 else max(1, day_offset - prev_day)
        prev_day = day_offset
        suggested_delay = "Immediate (Day 0)" if idx == 0 else f"{delay_days} days after previous email"

        stage = step_info.get("stage", f"Step {position}")
        purpose = str(step_info.get("goal", "Share value around {product_name}.")).format(**ctx)

        base_subject = subject_pool[idx % len(subject_pool)]
        subject = _apply_tone_to_subject(
            base_subject if idx == 0 else f"{stage}: {base_subject}",
            cleaned["tone"],
        )

        # Build distinct, stage-aware body content to avoid repetition across steps
        if position == 1:
            body = generate_body(cleaned, approach="standard", templates=templates)
        elif position == 2:
            body = (
                f"Following up on {ctx['product_name']}, here is a closer look at how it helps "
                f"{ctx['audience_label']} teams improve {ctx['keyword']}.\n\n"
                f"{ctx['description']}\n\n"
                "Let us know if you'd like a walkthrough tailored to your workflow."
            )
        elif position == 3:
            body = (
                f"Teams in {ctx['audience_label']} often look for practical ways to simplify "
                f"{ctx['keyword']}. {ctx['product_name']} brings those steps into one place "
                "so you can stay focused on results."
            )
        elif position == 4:
            offer_text = (
                f"You can still take advantage of {ctx['offer_details']}."
                if ctx["offer_details"]
                else f"Getting started with {ctx['product_name']} only takes a few minutes."
            )
            body = (
                f"As you evaluate {ctx['product_name']}, we wanted to highlight your next step.\n\n"
                f"{offer_text}\n\n"
                "Reach out if any questions come up before you decide."
            )
        else:
            body = (
                f"This is a quick final note on {ctx['product_name']} for your "
                f"{ctx['audience_label']} goals.\n\n"
                "Whenever the timing is right, you can revisit the details using the link below."
            )

        cta = generate_cta(
            campaign_type=cleaned["campaign_type"],
            tone=cleaned["tone"],
            product_name=cleaned["product_name"],
            cta_url=cleaned.get("cta_url", ""),
            templates=templates,
            variant_index=idx,
        )
        complete_email = _assemble_email_text(
            subject=subject,
            greeting=greeting,
            body=body,
            cta_formatted=cta["formatted"],
            signature=signature,
        )

        spam_analysis = analyze_spam_risk(subject=subject, body=body)
        engagement = estimate_engagement(
            subject=subject,
            body=body,
            cta=cta["label"],
            recipient_name=cleaned.get("recipient_name", ""),
            spam_score=spam_analysis["score"],
        )

        emails.append({
            "position": position,
            "stage": stage,
            "delay_days": delay_days,
            "suggested_delay": suggested_delay,
            "purpose": purpose,
            "subject": subject,
            "greeting": greeting,
            "body": body,
            "cta": cta,
            "signature": signature,
            "complete_email": complete_email,
            "spam_analysis": spam_analysis,
            "engagement_estimate": engagement,
        })

    if save_to_history:
        for item in emails:
            append_history_entry(
                {
                    "kind": f"sequence_step_{item['position']}",
                    "campaign_type": cleaned["campaign_type"],
                    "tone": cleaned["tone"],
                    "audience_type": cleaned["audience_type"],
                    "product_name": cleaned["product_name"],
                    "subject": item["subject"],
                    "body": item["body"],
                    "cta": item["cta"]["label"],
                    "spam_score": item["spam_analysis"]["score"],
                    "spam_risk_level": item["spam_analysis"]["risk_level"],
                    "engagement_score": item["engagement_estimate"]["score"],
                    "engagement_rating": item["engagement_estimate"]["rating"],
                },
                file_path=history_file,
            )

    return {
        "campaign_type": cleaned["campaign_type"],
        "tone": cleaned["tone"],
        "audience_type": cleaned["audience_type"],
        "product_name": cleaned["product_name"],
        "sequence_length": len(emails),
        "emails": emails,
    }
