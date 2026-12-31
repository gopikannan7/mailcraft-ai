# MailCraft AI — Intelligent Email Marketing & Smart Mail Platform

**Project ID:** `AI-CM-003`  
**Version:** `2.0.0` (Complete SaaS Redesign & Feature Enhancement)

**MailCraft AI** is a modular Python and Streamlit SaaS platform for email marketing drafting, campaign management, explainable email classification, and visual analytics. It operates offline using **template-based NLP generation** (NLTK + structured JSON), **Plotly** interactive charts, **Pandas** analytics, and **PBKDF2-HMAC-SHA256** local authentication—with optional environment-variable LLM configuration and automatic fallback.

---

## Problem Statement

Students, startups, and marketing teams often need a unified workspace to draft campaigns, test subject/body variants, check spam risk, organize messages, and review quality trends without relying on paid LLM APIs, external databases, or risky automated email sending.

## Objectives

- Deliver a modern SaaS experience with a custom SVG brand identity, **Light & Dark modes**, and responsive layout.
- Provide a formal Welcome Landing Page, local Authentication (salted PBKDF2 hashing), Demo Workspace, and User Profiles.
- Build an interactive 10-KPI, 12-chart Plotly Dashboard with AI Insights from real stored data.
- Provide a local Gmail-inspired **Smart Mail Workspace** with explainable email classification and phishing warnings.
- Offer an **Advanced AI Assistant** (generate, rewrite, summarize, reply, campaign strategist, quality analyzer) with modular LLM/NLP fallback.
- Support a **Professional Email Composer** (10-template gallery, undo/redo, HTML/TXT export), **Campaign Management CRUD**, **Smart Automation**, **Analytics Centre**, and **Settings**.

---

## Implemented vs. Planned Features

### Implemented (Verified)
- **Brand & Theme System:** Custom SVG logo, Light & Dark modes, 4 accent palettes, compact card toggle.
- **Onboarding & Auth:** Landing page, registration/login (`PBKDF2-HMAC-SHA256` with 16-byte random salt), clearly labelled Demo Workspace, User Profile, and honest offline password-reset status.
- **10-KPI, 12-Chart Plotly Dashboard:** Real-data charts + AI Insights + optional clearly labelled `[Sample]` demo dataset.
- **Smart Mail Workspace (Local):** 11 folders (`Compose`..`All Mail`), custom labels, filters, bulk actions, explainable classification (`Primary`, `Promotions`, `Social`, `Updates`, `Spam`, `Potential Phishing`, `Important`, `Low Priority`).
- **Advanced AI Assistant:** 8 writing styles, 10 rewrite actions with diff, email summarization, 5-style reply drafts, campaign strategist, quality analyzer, and env-var LLM detection with offline NLP fallback.
- **Professional Composer & Campaign Management:** 10-category template gallery, formatting toolbar, undo/redo, `.txt`/`.html` export, and full Campaign CRUD with statuses & activity logs.
- **Core Marketing Tools:** Email Generator, A/B Testing, 2–5 step Multi-Email Sequences, Spam Checker, Send-Time Advisor, Filterable Analytics Centre (CSV/JSON export), Smart Automation rules, Settings, and History.

### Planned / Future Enhancements
- Live OAuth Gmail/IMAP mailbox sync (not connected in this offline version).
- External SMTP/ESP email delivery and live open/click-rate tracking.
- SQLite migration if multi-thousand-record concurrency is required.

---

## Technology Stack

- **Language:** Python 3.12.10
- **Web UI:** Streamlit `1.69.0`
- **Charts:** Plotly `7.3.0`
- **NLP:** NLTK `3.10.4` (`punkt`, `punkt_tab`, `stopwords`, `vader_lexicon` with offline fallbacks)
- **Data Handling:** Pandas `3.1.2`
- **Security & Storage:** `hashlib.pbkdf2_hmac` + atomic local JSON (`data/*.json`)
- **Testing:** `unittest` / `pytest`

---

## Installation & Launch

```powershell
cd ai-email-marketing-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501` in your browser.

## Configuration

MailCraft AI runs offline out of the box using the **Template-based NLP Engine**.  
If you optionally want to configure backend environment variables for external LLM providers, copy `.env.example` to `.env` (never commit `.env`):

```powershell
Copy-Item .env.example .env
```

---

## AI Implementation

MailCraft AI uses a **modular AI engine** (`src/ai_assistant.py`):
- Checks `OPENAI_API_KEY` or `GEMINI_API_KEY` only in backend environment variables (never exposed in UI or committed to Git).
- When keys are absent (default offline mode), automatically uses the **Template-based NLP Engine** (`NLTK` + `templates.json` + rule-based scoring) and clearly displays this status in the UI.
- Engagement and spam scores are **heuristic estimates**, not real-world campaign predictions.

---

## Testing

```powershell
python -m unittest discover -s tests -v
```
- **60 automated unit & regression tests** covering auth, classification, AI assistant, campaign CRUD, automation, NLP, spam detection, engagement estimation, send-time advisor, storage recovery, validators, analytics, and UI helpers (**60 passed, 0 failed**).

---

## Screenshots

| Section | Screenshot |
| :--- | :--- |
| **Landing Page** | ![Landing Page](docs/screenshots/08_landing_page.png) |
| **Plotly Dashboard (Light)** | ![Dashboard Light](docs/screenshots/09_dashboard_plotly_light.png) |
| **Plotly Dashboard (Dark)** | ![Dashboard Dark](docs/screenshots/10_dashboard_plotly_dark.png) |
| **Smart Mail Workspace** | ![Smart Mail](docs/screenshots/11_smart_mail_workspace.png) |
| **AI Assistant** | ![AI Assistant](docs/screenshots/12_ai_assistant.png) |
| **Email Composer** | ![Email Composer](docs/screenshots/13_email_composer.png) |
| **Campaigns** | ![Campaigns](docs/screenshots/14_campaigns.png) |
| **Automation** | ![Automation](docs/screenshots/15_automation.png) |
| **Settings (AI Status)** | ![Settings](docs/screenshots/16_settings_ai.png) |

---

## Limitations

- Template-based NLP generation is used by default rather than an LLM.
- No external email provider or Gmail OAuth connection is active; no real emails are sent.
- Heuristic engagement/spam scores are drafting guidance only.
