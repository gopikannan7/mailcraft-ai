"""NLP utilities for text preprocessing, tokenization, keywords, and readability."""

from collections import Counter
import re
from typing import Any

from src.validators import sanitize_text

# Try importing NLTK; if unavailable, the module falls back to regex/built-in logic.
try:
    import nltk
    from nltk.corpus import stopwords as nltk_stopwords
    from nltk.sentiment import SentimentIntensityAnalyzer
    from nltk.tokenize import sent_tokenize, word_tokenize

    NLTK_INSTALLED = True
except ImportError:  # pragma: no cover - exercised when nltk is not installed
    nltk = None
    nltk_stopwords = None
    SentimentIntensityAnalyzer = None
    sent_tokenize = None
    word_tokenize = None
    NLTK_INSTALLED = False

# Built-in fallback English stopwords used when NLTK stopwords corpus is unavailable.
FALLBACK_STOPWORDS = frozenset({
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "can", "could", "did", "do", "does", "doing",
    "down", "during", "each", "few", "for", "from", "further", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his", "how",
    "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me", "more",
    "most", "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once",
    "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same",
    "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs",
    "them", "themselves", "then", "there", "these", "they", "this", "those", "through",
    "to", "too", "under", "until", "up", "very", "was", "we", "were", "what", "when",
    "where", "which", "while", "who", "whom", "why", "will", "with", "you", "your",
    "yours", "yourself", "yourselves",
})


def check_nltk_resources(download_if_missing: bool = False) -> dict[str, bool]:
    """
    Check availability of required NLTK corpora without raising errors.

    Args:
        download_if_missing: When True, attempts a quiet download of missing corpora.

    Returns:
        Dictionary mapping resource names to True/False availability.
    """
    resources = {
        "nltk_installed": NLTK_INSTALLED,
        "punkt": False,
        "stopwords": False,
        "vader_lexicon": False,
    }
    if not NLTK_INSTALLED or nltk is None:
        return resources

    resource_paths = {
        "punkt": ("tokenizers/punkt", "tokenizers/punkt_tab"),
        "stopwords": ("corpora/stopwords",),
        "vader_lexicon": (
            "sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt",
            "sentiment/vader_lexicon.zip",
            "sentiment/vader_lexicon/vader_lexicon.txt",
            "sentiment/vader_lexicon",
        ),
    }

    for name, paths in resource_paths.items():
        found = False
        for path in paths:
            try:
                nltk.data.find(path)
                found = True
                break
            except LookupError:
                continue

        if not found and download_if_missing:
            try:
                nltk.download(name, quiet=True)
                if name == "punkt":
                    nltk.download("punkt_tab", quiet=True)
                found = True
            except Exception:
                found = False

        resources[name] = found

    return resources


def preprocess_text(text: Any) -> str:
    """Normalize arbitrary input into clean, single-spaced text."""
    return sanitize_text(text)


def tokenize_words(
    text: Any,
    lowercase: bool = True,
    remove_punctuation: bool = True,
) -> list[str]:
    """
    Tokenize text into words using NLTK when available, else regex fallback.
    """
    cleaned = preprocess_text(text)
    if not cleaned:
        return []

    tokens: list[str]
    if NLTK_INSTALLED and word_tokenize is not None:
        try:
            tokens = word_tokenize(cleaned)
        except (LookupError, OSError):
            tokens = re.findall(r"[A-Za-z0-9']+", cleaned)
    else:
        tokens = re.findall(r"[A-Za-z0-9']+", cleaned)

    if remove_punctuation:
        tokens = [tok for tok in tokens if re.search(r"[A-Za-z0-9]", tok)]

    if lowercase:
        tokens = [tok.lower() for tok in tokens]

    return tokens


def split_sentences(text: Any) -> list[str]:
    """Split text into non-empty sentences using NLTK or punctuation regex."""
    cleaned = preprocess_text(text)
    if not cleaned:
        return []

    if NLTK_INSTALLED and sent_tokenize is not None:
        try:
            sentences = sent_tokenize(cleaned)
            return [s.strip() for s in sentences if s.strip()]
        except (LookupError, OSError):
            pass

    parts = re.split(r"(?<=[.!?])\s+", cleaned)
    return [part.strip() for part in parts if part.strip()]


def get_stopwords() -> set[str]:
    """Return English stopwords from NLTK if available, else the built-in set."""
    if NLTK_INSTALLED and nltk_stopwords is not None:
        try:
            return set(nltk_stopwords.words("english"))
        except (LookupError, OSError):
            pass
    return set(FALLBACK_STOPWORDS)


def extract_keywords(text: Any, top_n: int = 5) -> list[str]:
    """
    Extract the most frequent meaningful keywords from text.

    Filters out stopwords, punctuation, and short (< 3 char) or numeric tokens.
    """
    if top_n <= 0:
        return []

    tokens = tokenize_words(text, lowercase=True, remove_punctuation=True)
    if not tokens:
        return []

    stop_words = get_stopwords()
    filtered = [
        tok
        for tok in tokens
        if tok not in stop_words and len(tok) >= 3 and not tok.isdigit()
    ]
    if not filtered:
        return []

    counts = Counter(filtered)
    return [word for word, _ in counts.most_common(top_n)]


def analyze_sentiment(text: Any) -> dict[str, Any]:
    """
    Compute sentiment polarity using NLTK VADER when available, else neutral fallback.
    """
    cleaned = preprocess_text(text)
    if not cleaned:
        return {"compound": 0.0, "label": "Neutral", "method": "empty"}

    if NLTK_INSTALLED and SentimentIntensityAnalyzer is not None:
        try:
            analyzer = SentimentIntensityAnalyzer()
            scores = analyzer.polarity_scores(cleaned)
            compound = round(float(scores.get("compound", 0.0)), 3)
            if compound >= 0.2:
                label = "Positive"
            elif compound <= -0.2:
                label = "Negative"
            else:
                label = "Neutral"
            return {"compound": compound, "label": label, "method": "nltk_vader"}
        except (LookupError, OSError):
            pass

    return {"compound": 0.0, "label": "Neutral", "method": "fallback"}


def analyze_readability_and_length(text: Any) -> dict[str, Any]:
    """
    Compute word count, sentence count, averages, and a simple readability label.
    """
    cleaned = preprocess_text(text)
    if not cleaned:
        return {
            "char_count": 0,
            "word_count": 0,
            "sentence_count": 0,
            "avg_words_per_sentence": 0.0,
            "avg_word_length": 0.0,
            "readability_level": "Empty",
        }

    words = tokenize_words(cleaned, lowercase=False, remove_punctuation=True)
    sentences = split_sentences(cleaned)
    word_count = len(words)
    sentence_count = max(len(sentences), 1) if word_count > 0 else 0

    avg_words_per_sentence = round(word_count / sentence_count, 2) if sentence_count else 0.0
    avg_word_length = (
        round(sum(len(w) for w in words) / word_count, 2) if word_count else 0.0
    )

    if word_count == 0:
        readability_level = "Empty"
    elif avg_words_per_sentence <= 15 and avg_word_length <= 5.5:
        readability_level = "Easy"
    elif avg_words_per_sentence <= 22:
        readability_level = "Moderate"
    else:
        readability_level = "Dense"

    return {
        "char_count": len(cleaned),
        "word_count": word_count,
        "sentence_count": sentence_count,
        "avg_words_per_sentence": avg_words_per_sentence,
        "avg_word_length": avg_word_length,
        "readability_level": readability_level,
    }
