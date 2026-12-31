# Internship Project Report: MailCraft AI — Complete SaaS Platform

**Project ID:** AI-CM-003  
**Application Name:** MailCraft AI — Intelligent Email Marketing Assistant  
**Version:** 2.0.0  
**Technology Stack:** Python 3.12.10, Streamlit, Plotly, NLTK, Pandas, JSON  

---

## 1. Introduction

**MailCraft AI (`AI-CM-003`)** is an intelligent email marketing and local email management platform built in Python. Starting from a 7-page template-based NLP drafting tool, the platform was redesigned into a full multi-user SaaS application featuring Light/Dark theming, local authentication, a 12-chart Plotly dashboard, a Gmail-inspired Smart Mail Workspace, an AI Email Assistant, a rich Email Composer, Campaign Management CRUD, Smart Automation, and Settings.

## 2. Problem Statement & Objectives

Marketing teams and students need an integrated, safe, offline-capable environment to draft campaigns, evaluate spam risk, organize messages, and track quality trends without paying for cloud LLM APIs or risking accidental live email blasts. Our objective was to deliver a commercial-grade SaaS UI/UX backed by modular, testable Python code and transparent heuristic scoring.

## 3. System Architecture & Modules

- **Design System (`ui/theme.py`, `ui/styles.py`):** Custom base64-SVG brand logo, Light/Dark mode tokens, 4 accent palettes, responsive CSS, and `st.html()` email previews.
- **Authentication & Profiles (`src/auth.py`, `ui/landing_page.py`, `ui/login_page.py`):** Salted `PBKDF2-HMAC-SHA256` password hashing (`260,000` iterations), registration, login, Demo Workspace, per-user isolated JSON storage, and profile preferences.
- **Dashboard & Analytics (`src/analytics.py`, `ui/dashboard_tab.py`, `ui/analytics_tab.py`):** 10 KPI cards, 12 interactive Plotly charts, AI Insights, filterable analytics, CSV/JSON export, and a clearly labelled `[Sample]` demo dataset option.
- **Smart Mail Workspace (`src/classification_engine.py`, `ui/inbox_tab.py`):** 11 local folders, custom labels, bulk actions, and explainable classification (`Primary`, `Promotions`, `Social`, `Updates`, `Spam`, `Potential Phishing`, `Important`, `Low Priority`).
- **AI Assistant (`src/ai_assistant.py`, `ui/ai_assistant_tab.py`):** 6-tab assistant (8 writing styles, 10 rewrite actions, summarization, reply drafting, campaign strategist, quality analyzer) with env-var LLM detection and offline NLP fallback.
- **Composer, Campaigns & Automation (`src/campaign_manager.py`, `src/notification_service.py`, `ui/composer_tab.py`, `ui/campaign_tab.py`, `ui/automation_tab.py`, `ui/settings_tab.py`):** 10-template gallery, undo/redo composer, Campaign CRUD, local automation rules/alerts, and 5-tab Settings.

## 4. Testing & Verification Results

- **Automated Unit & Regression Tests:** `python -m unittest discover -s tests -v` — **60 passed, 0 failed** across 13 test files.
- **Live Browser Verification (`http://localhost:8501`):** Verified Landing Page, Login/Demo Workspace, Profile, Light & Dark modes, 10 KPIs + 12 Plotly charts, Smart Mail Workspace, AI Assistant, Email Composer, Campaigns, Automation, Settings (fixed a `StreamlitDuplicateElementKey` on `theme_mode`), Analytics, and History with **0 Streamlit exceptions**.

## 5. Limitations & Conclusion

- **Limitations:** Default generation is template-based NLP (not an LLM); engagement and spam scores are heuristic estimates; no external Gmail OAuth or SMTP sending is performed.
- **Conclusion:** MailCraft AI (`AI-CM-003`) delivers a polished, modular, and thoroughly tested SaaS email marketing platform ready for demonstration and evaluation.
