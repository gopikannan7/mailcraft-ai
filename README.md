# MailCraft AI — AI Email Marketing Assistant

**Project ID:** `AI-CM-003`  
**Version:** `1.0.0`

MailCraft AI is a modular Python and Streamlit web application for drafting, analyzing, and organizing marketing emails offline. It uses **template-based NLP generation** (powered by NLTK and structured JSON datasets) and **heuristic scoring** to help marketers write clearer, lower-spam-risk campaigns without external LLM APIs or automated email sending.

---

## Problem Statement

Early-stage teams, students, and small businesses often struggle to draft consistent marketing emails that balance personalization, clear calls to action (CTAs), tone consistency, and low spam-trigger risk. Existing tools frequently require paid LLM APIs, complex databases, or risky automated sending integrations.

## Objectives

- Build an offline, beginner-readable, modular Python application for email marketing drafting.
- Use NLTK for text preprocessing, keyword/topic extraction, readability metrics, and sentiment support.
- Use JSON files (instead of a database) for templates, spam rules, send-time guidance, and campaign history.
- Provide a clean Streamlit interface for single-email drafting, A/B testing, multi-email sequences, spam checking, and Pandas-based analytics.
- Ensure every core module is covered by automated unit tests.

---

## Features

### Core Features
1. **Subject Line Generation:** Multiple campaign-, audience-, and tone-aware subject options.
2. **Email Body Generation:** Coherent, template-based NLP copy tailored to product benefits and offers.
3. **Personalized Greetings:** Recipient name and company personalization with safe audience fallbacks.
4. **CTA Generation:** Campaign-aligned calls to action with optional destination URLs.
5. **Email Signature Generation:** Structured signatures that handle missing optional fields gracefully.
6. **Spam Word Detection:** Categorized trigger-word scanning, formatting checks (`!`, ALL-CAPS, URL count), and safer alternatives.

### Advanced Features
1. **A/B Testing:** Side-by-side Variant A (direct opening) and Variant B (question hook) comparison with heuristic scores.
2. **Multi-Email Campaign Sequences:** 2–5 step drip sequences (Welcome, Promotional, Follow-up, Re-engagement) with suggested delays and purposes.
3. **Tone Customization:** Supports `Professional`, `Friendly`, `Persuasive`, `Informative`, `Enthusiastic`, `Urgent`, and `Casual`.
4. **Heuristic Engagement Estimation:** Explainable 0–100 score across subject length, personalization, CTA, readability, body length, and spam penalty.
5. **Best Send-Time Suggestions:** Audience- and campaign-based day/time-window guidance across supported timezones.
6. **History & Analytics:** JSON-backed history with Pandas aggregations, charts, and `.txt`/`.json` downloads.

---

## Technology Stack

- **Language:** Python 3.12
- **NLP:** NLTK (`punkt`, `punkt_tab`, `stopwords`, `vader_lexicon` with regex/lexicon fallbacks)
- **Data Handling:** Pandas
- **Storage:** Local JSON files (`data/*.json`) with atomic writes and corruption backup recovery
- **Web Interface:** Streamlit
- **Testing:** Python `unittest` / `pytest`

---

## Project Architecture

1. **Presentation Layer (`app.py`, `ui/`):** Streamlit multipage UI, custom SaaS styling, `st.html()` email preview cards, and `st.session_state` persistence.
2. **Application Layer (`src/email_generator.py`, `src/analytics.py`):** Email assembly, A/B variant generation, drip sequences, and Pandas campaign summaries.
3. **NLP & Scoring Layer (`src/nlp_engine.py`, `src/spam_detector.py`, `src/engagement_estimator.py`, `src/send_time_advisor.py`):** Tokenization, keyword extraction, spam-risk scoring, heuristic engagement estimation, and send-time lookup.
4. **Data & Validation Layer (`src/config.py`, `src/validators.py`, `src/storage.py`, `data/*.json`):** Input sanitization, validation, and atomic JSON persistence.

---

## Folder Structure

```text
ai-email-marketing-assistant/
├── app.py                        # Streamlit entry point (MailCraft AI)
├── requirements.txt              # Python dependencies
├── README.md                     # Project documentation
├── PROJECT_REPORT.md             # Internship project report
├── .gitignore                    # Git exclusion rules
├── data/
│   ├── templates.json            # Email & sequence templates
│   ├── spam_words.json           # Categorized spam triggers & replacements
│   ├── send_times.json           # Audience & campaign send-time rules
│   └── history.json              # Saved campaign history
├── docs/
│   └── screenshots/              # Rendered UI screenshots
├── src/
│   ├── config.py                 # Constants, paths, supported options
│   ├── validators.py             # Input validation & sanitization
│   ├── storage.py                # Safe JSON I/O & corruption recovery
│   ├── nlp_engine.py             # NLTK preprocessing, keywords, readability
│   ├── spam_detector.py          # Spam word & formatting risk detector
│   ├── engagement_estimator.py   # Explainable heuristic engagement scorer
│   ├── send_time_advisor.py      # Send-time recommendation engine
│   ├── email_generator.py        # Single email, A/B, and sequence engine
│   └── analytics.py              # Pandas-based campaign analytics
├── ui/
│   ├── styles.py                 # CSS, HTML preview card, download helpers
│   ├── dashboard_tab.py          # Workspace Dashboard view
│   ├── generator_tab.py          # Email Generator view
│   ├── ab_testing_tab.py         # A/B Testing Studio view
│   ├── sequence_tab.py           # Multi-Email Sequences view
│   ├── spam_checker_tab.py       # Spam Checker view
│   ├── analytics_tab.py          # Campaign Analytics view
│   └── history_tab.py            # History viewer & clearing controls
└── tests/
    ├── test_validators.py
    ├── test_storage.py
    ├── test_nlp_engine.py
    ├── test_spam_detector.py
    ├── test_engagement_estimator.py
    ├── test_send_time_advisor.py
    ├── test_email_generator.py
    ├── test_analytics.py
    └── test_ui_helpers.py
```

---

## Installation & Setup

1. **Clone or open the project directory:**
   ```bash
   cd ai-email-marketing-assistant
   ```
2. **Create and activate a virtual environment (recommended):**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   ```
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Download NLTK corpora (optional; the app also includes offline fallbacks):**
   ```bash
   python -c "import nltk; [nltk.download(p) for p in ('punkt', 'punkt_tab', 'stopwords', 'vader_lexicon')]"
   ```

---

## Launching the Application

```bash
python -m streamlit run app.py
```
Then open `http://localhost:8501` in your browser.

---

## Example Usage

```python
from src.email_generator import generate_email

result = generate_email({
    "product_name": "PulseCRM",
    "description": "Automate customer follow-ups and organize pipeline notes in one workspace.",
    "campaign_type": "Welcome email",
    "tone": "Friendly",
    "audience_type": "B2B",
    "recipient_name": "Sarah",
    "recipient_company": "Acme Corp",
    "offer_details": "14-day guided onboarding",
    "cta_url": "https://pulsecrm.example.com/start",
})

print(result["complete_email"])
print("Spam Risk:", result["spam_analysis"]["risk_level"])
print("Heuristic Engagement:", result["engagement_estimate"]["score"])
```

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```

---

## Screenshots

| View | Screenshot |
| :--- | :--- |
| **Workspace Dashboard** | ![Dashboard](docs/screenshots/01_dashboard.png) |
| **Email Generator** | ![Email Generator](docs/screenshots/02_email_generator.png) |
| **A/B Testing Studio** | ![A/B Testing](docs/screenshots/03_ab_testing.png) |
| **Multi-Email Sequences** | ![Multi-Email Sequences](docs/screenshots/04_multi_email_sequences.png) |
| **Spam Checker** | ![Spam Checker](docs/screenshots/05_spam_checker.png) |
| **Campaign Analytics** | ![Campaign Analytics](docs/screenshots/06_campaign_analytics.png) |
| **Generation History** | ![History](docs/screenshots/07_history.png) |

---

## Limitations

- **Template-Based NLP Generation:** Emails are assembled deterministically from JSON templates and NLTK keyword extraction; no generative LLM or GPT model is used.
- **Heuristic Estimates Only:** Engagement scores and spam-risk scores are rule-based drafting aids, not predictions of real-world open rates, click-through rates, or inbox deliverability.
- **No Automated Sending:** MailCraft AI is a drafting and analysis tool and does not send emails to real recipients.

## Future Enhancements

- Optional integration with an external LLM API behind a user-configured key for free-form rewriting.
- Custom user-editable template sets directly inside the Streamlit UI.
- Export to HTML email templates with responsive inline styling.
