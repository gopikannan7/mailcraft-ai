"""Modular AI Assistant engine with environment-based LLM detection and NLP fallback."""

import os
import re
from typing import Any

from src.email_generator import generate_email, generate_sequence
from src.engagement_estimator import estimate_engagement
from src.nlp_engine import (
    analyze_readability_and_length,
    extract_keywords,
    preprocess_text,
    split_sentences,
)
from src.spam_detector import analyze_spam_risk
from src.validators import sanitize_text

ASSISTANT_STYLES = (
    "Professional",
    "Friendly",
    "Formal",
    "Persuasive",
    "Informative",
    "Enthusiastic",
    "Conversational",
    "Minimalist",
)

STYLE_TO_CORE_TONE = {
    "Professional": "Professional",
    "Friendly": "Friendly",
    "Formal": "Professional",
    "Persuasive": "Persuasive",
    "Informative": "Informative",
    "Enthusiastic": "Enthusiastic",
    "Conversational": "Friendly",
    "Minimalist": "Informative",
}

REWRITE_ACTIONS = (
    "Improve grammar",
    "Rewrite professionally",
    "Make it shorter",
    "Make it clearer",
    "Make it more persuasive",
    "Change the tone",
    "Improve the subject",
    "Strengthen the CTA",
    "Remove repetitive content",
    "Simplify complex language",
)

REPLY_STYLES = ("Professional", "Friendly", "Short", "Detailed", "Follow-up")


def get_ai_provider_status(preferred_provider: str = "Template NLP (Offline)") -> dict[str, Any]:
    """
    Check backend environment variables for optional LLM keys without exposing secrets.
    Always falls back to the local template-based NLP engine when keys are absent.
    """
    has_openai = bool(os.environ.get("OPENAI_API_KEY", "").strip())
    has_gemini = bool(os.environ.get("GEMINI_API_KEY", "").strip())

    if preferred_provider == "OpenAI" and has_openai:
        return {"provider": "OpenAI (Configured)", "using_llm": True, "fallback_active": False}
    if preferred_provider == "Gemini" and has_gemini:
        return {"provider": "Gemini (Configured)", "using_llm": True, "fallback_active": False}

    return {
        "provider": "Template-based NLP Engine (Offline Fallback)",
        "using_llm": False,
        "fallback_active": True,
        "openai_configured": has_openai,
        "gemini_configured": has_gemini,
    }


def generate_assistant_email(
    objective: str,
    audience: str,
    product_name: str,
    main_message: str,
    style: str = "Professional",
    cta_text: str = "",
    keywords: str = "",
    length: str = "Medium",
) -> dict[str, Any]:
    """Generate a structured email with preview text across 8 writing styles."""
    core_tone = STYLE_TO_CORE_TONE.get(style, "Professional")
    description = sanitize_text(main_message)
    if keywords.strip():
        description = f"{description} Focus areas: {sanitize_text(keywords)}."

    campaign_map = {
        "welcome": "Welcome email",
        "promo": "Promotional email",
        "newsletter": "Newsletter",
        "follow": "Follow-up email",
        "re-engage": "Re-engagement email",
    }
    obj_lower = objective.lower()
    ctype = next((v for k, v in campaign_map.items() if k in obj_lower), "Product Launch")

    base = generate_email({
        "product_name": product_name,
        "description": description,
        "campaign_type": ctype,
        "tone": core_tone,
        "audience_type": audience,
        "offer_details": sanitize_text(objective),
    })

    body = base["body"]
    if style == "Minimalist" or length == "Short":
        sentences = split_sentences(body)
        body = " ".join(sentences[:2]) if sentences else body
    elif style == "Formal":
        body = body.replace("We're", "We are").replace("you're", "you are").replace("!", ".")
    elif length == "Detailed":
        body = (
            f"{body}\n\n"
            f"Objective alignment: {sanitize_text(objective)}. "
            "Reply directly if you would like a tailored walkthrough for your team."
        )

    if cta_text.strip():
        base["cta"]["label"] = sanitize_text(cta_text)
        base["cta"]["formatted"] = f"Next step: {base['cta']['label']}"

    preview_text = (split_sentences(body)[0] if split_sentences(body) else body)[:95]

    return {
        "subject_lines": base["subject_options"],
        "subject": base["subject"],
        "preview_text": preview_text,
        "greeting": base["greeting"],
        "body": body,
        "cta": base["cta"],
        "signature": base["signature"],
        "style": style,
        "engine_status": get_ai_provider_status(),
    }


def rewrite_email(
    subject: str,
    body: str,
    action: str,
    target_tone: str = "Professional",
) -> dict[str, Any]:
    """Rewrite an existing email while preserving the original for side-by-side comparison."""
    orig_subj = preprocess_text(subject)
    orig_body = str(body).strip()
    if not orig_subj and not orig_body:
        raise ValueError("Please provide a subject or email body to rewrite.")

    new_subj = orig_subj
    new_body = orig_body
    notes: list[str] = []

    if action == "Improve grammar":
        new_body = re.sub(r"\s+([,.!?])", r"\1", re.sub(r"[ \t]+", " ", orig_body))
        sentences = split_sentences(new_body)
        new_body = " ".join(s[:1].upper() + s[1:] for s in sentences if s)
        notes.append("Normalized spacing, punctuation, and sentence capitalization.")
    elif action == "Rewrite professionally":
        new_body = orig_body.replace("Hey ", "Hello ").replace("hey ", "hello ").replace("!", ".")
        notes.append("Replaced casual phrasing and exclamation marks with formal business phrasing.")
    elif action == "Make it shorter":
        sentences = split_sentences(orig_body)
        new_body = " ".join(sentences[: max(1, len(sentences) // 2)]) if len(sentences) > 2 else orig_body
        notes.append("Condensed body to the core opening sentences.")
    elif action == "Make it clearer":
        sentences = split_sentences(orig_body)
        new_body = "\n\n".join(sentences)
        notes.append("Separated sentences into scannable paragraphs.")
    elif action == "Make it more persuasive":
        new_body = f"{orig_body}\n\nTake the next step today to see measurable workflow results."
        notes.append("Added an outcome-focused closing statement.")
    elif action == "Change the tone":
        if target_tone in ("Friendly", "Enthusiastic", "Conversational"):
            new_body = f"Hi there,\n\n{orig_body}\n\nLooking forward to hearing your thoughts!"
        else:
            new_body = f"Hello,\n\n{orig_body}\n\nPlease let us know how you would like to proceed."
        notes.append(f"Adapted framing to '{target_tone}' tone.")
    elif action == "Improve the subject":
        kws = extract_keywords(orig_body, top_n=2)
        topic = " & ".join(kws) if kws else "your workflow"
        new_subj = f"Quick update on {topic}"[:60]
        notes.append("Refined subject line around key body topics within 60 characters.")
    elif action == "Strengthen the CTA":
        new_body = f"{orig_body}\n\nNext step: Schedule a 15-minute walkthrough or reply to get started."
        notes.append("Added a specific, action-oriented call to action.")
    elif action == "Remove repetitive content":
        seen: set[str] = set()
        unique_sentences: list[str] = []
        for s in split_sentences(orig_body):
            key = s.lower()
            if key not in seen:
                seen.add(key)
                unique_sentences.append(s)
        new_body = " ".join(unique_sentences)
        notes.append("Removed duplicate sentences.")
    elif action == "Simplify complex language":
        replacements = {"utilize": "use", "facilitate": "help", "commence": "start", "leverage": "use", "subsequently": "then"}
        new_body = orig_body
        for old, new in replacements.items():
            new_body = re.sub(rf"\b{old}\b", new, new_body, flags=re.IGNORECASE)
        notes.append("Replaced complex words with plain-language alternatives.")

    return {
        "action": action,
        "original_subject": orig_subj,
        "original_body": orig_body,
        "rewritten_subject": new_subj,
        "rewritten_body": new_body,
        "notes": notes,
        "engine": get_ai_provider_status()["provider"],
    }


def summarize_email(text: str) -> dict[str, Any]:
    """Summarize an imported email into key points, dates, tasks, questions, and suggested reply."""
    clean = str(text).strip()
    if not clean:
        raise ValueError("Please paste an email message to summarize.")

    sentences = split_sentences(clean)
    short_summary = " ".join(sentences[:2]) if sentences else clean[:180]
    main_points = sentences[:4]

    date_matches = re.findall(
        r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|"
        r"Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|\d{1,2}/\d{1,2}(?:/\d{2,4})?)\b",
        clean,
        flags=re.IGNORECASE,
    )
    tasks = [s for s in sentences if any(w in s.lower() for w in ("please", "review", "send", "complete", "confirm", "schedule"))]
    questions = [s for s in sentences if s.strip().endswith("?")]

    suggested_reply = generate_reply(clean, style="Professional")["reply_text"]

    return {
        "short_summary": short_summary,
        "main_points": main_points,
        "important_dates": sorted(set(date_matches)),
        "tasks": tasks,
        "questions": questions,
        "suggested_reply": suggested_reply,
    }


def generate_reply(original_message: str, style: str = "Professional") -> dict[str, Any]:
    """Draft a reply for user review (never sends automatically)."""
    clean = preprocess_text(original_message)
    kws = extract_keywords(clean, top_n=2)
    topic = kws[0] if kws else "your message"

    templates = {
        "Professional": f"Hello,\n\nThank you for your note regarding {topic}. I have reviewed the details and will follow up with the next steps shortly.\n\nBest regards,",
        "Friendly": f"Hi there,\n\nThanks so much for reaching out about {topic}! Happy to help—let me know what works best for you.\n\nWarmly,",
        "Short": f"Hi,\n\nThanks for the update on {topic}. Confirmed—I will get back to you soon.\n\nBest,",
        "Detailed": f"Hello,\n\nThank you for sharing the context around {topic}. Here is how we can proceed:\n1. Confirm the timeline and key requirements.\n2. Review any open questions together.\n3. Finalize the next milestone.\n\nBest regards,",
        "Follow-up": f"Hello,\n\nJust following up on {topic} to see if you had any additional questions or feedback.\n\nBest regards,",
    }
    return {
        "style": style,
        "reply_text": templates.get(style, templates["Professional"]),
        "approval_required": True,
        "note": "Draft only — review and approve before copying or saving.",
    }


def plan_campaign_strategy(objective: str, product_name: str, audience: str = "B2B") -> dict[str, Any]:
    """Suggest a structured campaign strategy and sequence plan from a business objective."""
    clean_obj = sanitize_text(objective)
    clean_prod = sanitize_text(product_name) or "Your Product"
    obj_lower = clean_obj.lower()

    if "welcome" in obj_lower or "onboard" in obj_lower:
        ctype, tone = "Welcome email", "Friendly"
    elif "promo" in obj_lower or "discount" in obj_lower or "sale" in obj_lower:
        ctype, tone = "Promotional email", "Persuasive"
    elif "re-engag" in obj_lower or "inactive" in obj_lower:
        ctype, tone = "Re-engagement email", "Friendly"
    elif "follow" in obj_lower:
        ctype, tone = "Follow-up email", "Professional"
    else:
        ctype, tone = "Product Launch", "Professional"

    seq = generate_sequence({
        "product_name": clean_prod,
        "description": clean_obj or f"Help {audience} teams achieve better results with {clean_prod}.",
        "campaign_type": ctype,
        "tone": tone,
        "audience_type": audience,
        "sequence_length": 3,
    })

    return {
        "campaign_type": ctype,
        "target_audience": audience,
        "objective": clean_obj,
        "suggested_tone": tone,
        "email_structure": ["Hook / Context", "Core Value Proposition", "Offer / Proof", "Single Clear CTA"],
        "subject_ideas": [e["subject"] for e in seq["emails"]],
        "cta_ideas": [e["cta"]["label"] for e in seq["emails"]],
        "sequence_plan": [
            {"position": e["position"], "stage": e["stage"], "delay": e["suggested_delay"], "purpose": e["purpose"]}
            for e in seq["emails"]
        ],
        "disclaimer": "These recommendations are template-NLP suggestions for planning only.",
    }


def analyze_email_quality(subject: str, body: str, cta: str = "", recipient_name: str = "") -> dict[str, Any]:
    """Run transparent quality analysis: grammar, readability, repetition, spam, and engagement."""
    spam = analyze_spam_risk(subject=subject, body=body)
    engagement = estimate_engagement(
        subject=subject, body=body, cta=cta, recipient_name=recipient_name, spam_score=spam["score"]
    )
    readability = analyze_readability_and_length(body)

    sentences = split_sentences(body)
    lowered = [s.lower() for s in sentences]
    repeated_count = len(lowered) - len(set(lowered))

    grammar_notes: list[str] = []
    if body.strip() and not body.strip().endswith((".", "!", "?")):
        grammar_notes.append("Email body does not end with terminal punctuation.")
    if re.search(r"  +", body):
        grammar_notes.append("Contains extra consecutive spaces.")
    if not grammar_notes:
        grammar_notes.append("Basic punctuation and spacing look clean.")

    return {
        "engagement_score": engagement["score"],
        "engagement_rating": engagement["rating"],
        "spam_score": spam["score"],
        "spam_risk_level": spam["risk_level"],
        "readability": readability,
        "repetition_count": repeated_count,
        "grammar_notes": grammar_notes,
        "tips": engagement["tips"] + spam["suggestions"],
    }
