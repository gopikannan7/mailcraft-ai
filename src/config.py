"""Central configuration constants and file paths for AI Email Marketing Assistant."""

from pathlib import Path

# Project metadata
PROJECT_TITLE = "AI Email Marketing Assistant"
PROJECT_ID = "AI-CM-003"
APP_VERSION = "2.0.0"

# Directory and file paths resolved relative to the repository root
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

TEMPLATES_FILE = DATA_DIR / "templates.json"
SPAM_WORDS_FILE = DATA_DIR / "spam_words.json"
SEND_TIMES_FILE = DATA_DIR / "send_times.json"
HISTORY_FILE = DATA_DIR / "history.json"
USERS_FILE = DATA_DIR / "users.json"
USER_DATA_DIR = DATA_DIR / "users"

# Supported campaign configuration options
SUPPORTED_TONES = (
    "Professional",
    "Friendly",
    "Persuasive",
    "Informative",
    "Enthusiastic",
    "Urgent",
    "Casual",
)

CAMPAIGN_TYPES = (
    "Product Launch",
    "Newsletter",
    "Promotion",
    "Follow-up",
    "Re-engagement",
    "Welcome",
)

AUDIENCE_TYPES = (
    "B2B",
    "B2C",
    "E-commerce",
    "SaaS",
    "Education",
)

SUPPORTED_TIMEZONES = (
    "UTC",
    "America/New_York",
    "America/Chicago",
    "America/Los_Angeles",
    "Europe/London",
    "Asia/Kolkata",
)

# Input validation and generation bounds
MAX_PRODUCT_NAME_LENGTH = 100
MAX_DESCRIPTION_LENGTH = 1000
MAX_NAME_LENGTH = 80
MAX_SUBJECT_LENGTH = 120
IDEAL_SUBJECT_MIN = 30
IDEAL_SUBJECT_MAX = 60

MIN_AB_VARIANTS = 2
MAX_AB_VARIANTS = 3
MIN_SEQUENCE_LENGTH = 2
MAX_SEQUENCE_LENGTH = 5
