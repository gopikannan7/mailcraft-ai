# Internship Project Report: MailCraft AI — AI Email Marketing Assistant

**Project ID:** AI-CM-003  
**Application Name:** MailCraft AI  
**Subtitle:** Intelligent Email Marketing Assistant  
**Technology Stack:** Python 3.12, NLTK, Pandas, JSON, Streamlit  

---

## 1. Introduction

Email marketing remains one of the highest-return digital communication channels, yet crafting effective campaigns requires balancing subject-line clarity, personalization, tone, call-to-action (CTA) focus, and spam-filter safety. **MailCraft AI (`AI-CM-003`)** is a self-contained Python web application built to assist marketers in drafting, evaluating, and organizing email campaigns in a structured, offline environment.

## 2. Problem Statement

Creating high-quality marketing emails manually is time-consuming, while many commercial tools depend on paid cloud APIs, complex database infrastructure, or automated mailers that pose risks during experimentation. There is a need for an accessible, modular, and testable drafting assistant that provides structured copy generation, spam-risk feedback, and campaign analytics using lightweight local storage.

## 3. Objectives

- Design a clean, modular Python architecture separating UI, generation, NLP/scoring, and JSON persistence.
- Implement **template-based NLP** email generation supporting multiple campaign types, tones, personalized greetings, CTAs, and signatures.
- Provide A/B variant generation and 2–5 step multi-email drip sequences.
- Build a transparent spam-word detector, heuristic engagement estimator, and audience-based send-time advisor.
- Persist generation history in JSON and analyze drafting metrics with Pandas.
- Deliver a modern SaaS-style Streamlit web interface verified by automated unit tests and end-to-end browser checks.

## 4. Technologies Used

- **Python 3.12.10:** Core programming language.
- **NLTK:** Tokenization, stopword filtering, sentence splitting, and VADER sentiment support (with graceful regex/lexicon fallbacks).
- **Pandas:** DataFrame construction and aggregate campaign analytics.
- **JSON:** Local storage for templates, spam triggers, send-time benchmarks, and history (`data/*.json`).
- **Streamlit:** Interactive web interface with sidebar navigation, `st.html()` email previews, charts, and file downloads.
- **unittest:** Automated unit and regression testing across all modules.

## 5. System Modules

1. **Foundation & Data Layer (`src/config.py`, `src/validators.py`, `src/storage.py`):** Centralizes configuration, validates and sanitizes all user inputs, and performs atomic JSON reads/writes with automatic backup recovery for corrupted files.
2. **NLP & Scoring Layer (`src/nlp_engine.py`, `src/spam_detector.py`, `src/engagement_estimator.py`, `src/send_time_advisor.py`):** Extracts grammatical topic phrases, measures readability, detects categorized spam triggers with safer replacements, computes explainable 0–100 heuristic engagement scores, and recommends send windows by audience and campaign type.
3. **Generation & Analytics Layer (`src/email_generator.py`, `src/analytics.py`):** Generates single emails, side-by-side A/B variants, and multi-email sequences; summarizes saved campaigns using Pandas without fabricating real-world open or click rates.
4. **Presentation Layer (`app.py`, `ui/*.py`):** Provides seven interactive views: Dashboard, Email Generator, A/B Testing, Multi-Email Sequences, Spam Checker, Campaign Analytics, and History.

## 6. Implementation Summary

The project was delivered in five structured phases:
- **Phase 1:** Created the folder layout, configuration, input validators, atomic JSON storage, and initial datasets.
- **Phase 2:** Implemented the NLTK engine (including zipped `vader_lexicon` detection), spam detector, heuristic engagement estimator, and send-time advisor.
- **Phase 3:** Built the email, A/B variant, and sequence generator plus Pandas analytics, followed by a quality review fixing verb-keyword phrasing and smoothing subject-line scoring thresholds.
- **Phase 4:** Developed the MailCraft AI Streamlit interface with `st.session_state` persistence, `.txt`/`.json` downloads, and `st.html()` email preview cards.
- **Phase 5:** Completed final code review, `.gitignore` configuration, end-to-end screenshot verification, and documentation.

## 7. Testing Results

All unit and regression tests were executed using Python 3.12.10:

```powershell
python -m unittest discover -s tests -v
```

- **Total Tests Executed:** 43
- **Passed:** 43
- **Failed:** 0
- **Coverage:** Input validation, JSON corruption recovery, NLTK fallback & VADER resource detection, spam detection, heuristic engagement scoring, send-time fallback logic, all 5 campaign types & tones, A/B variants, multi-email sequences, Pandas analytics, and UI download/badge helpers.

In addition, all seven Streamlit views were launched and verified live at `http://localhost:8501` with zero runtime exceptions.

## 8. Screenshots

Actual application screenshots are stored in `docs/screenshots/`:
- `01_dashboard.png` — Workspace Dashboard KPIs and charts
- `02_email_generator.png` — Email Generator form, preview card, and insights
- `03_ab_testing.png` — Side-by-side Variant A and Variant B comparison
- `04_multi_email_sequences.png` — 3-step drip sequence with delays and purposes
- `05_spam_checker.png` — High-risk spam detection and safer alternatives
- `06_campaign_analytics.png` — Pandas-powered campaign metrics and charts
- `07_history.png` — Saved generation history and clear confirmation

## 9. Limitations & Future Scope

- **Limitations:** Content generation relies on deterministic JSON templates and NLTK keyword extraction rather than a large language model (LLM). Engagement and spam scores are heuristic drafting estimates, not live deliverability predictions, and no actual emails are sent.
- **Future Scope:** Adding optional user-supplied LLM rewriting, in-app template editing, and responsive HTML email export.

## 10. Conclusion

MailCraft AI (`AI-CM-003`) fulfills all required and advanced project specifications using clean, beginner-friendly, modular Python code. With 43 passing automated tests and a verified Streamlit interface, the system provides a reliable foundation for offline email marketing drafting and analysis.
