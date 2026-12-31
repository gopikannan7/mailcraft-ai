"""Unit tests for Phase 2 NLP engine (including fallback behavior)."""

import unittest
from unittest.mock import MagicMock, patch

import src.nlp_engine as nlp_engine
from src.nlp_engine import (
    analyze_readability_and_length,
    analyze_sentiment,
    check_nltk_resources,
    extract_keywords,
    get_stopwords,
    preprocess_text,
    split_sentences,
    tokenize_words,
)


class TestNLPEngine(unittest.TestCase):
    """Verify preprocessing, tokenization, keyword extraction, and readability."""

    def test_preprocess_and_tokenize(self) -> None:
        self.assertEqual(preprocess_text("  Hello   NLTK!\n "), "Hello NLTK!")
        self.assertEqual(preprocess_text(None), "")

        tokens = tokenize_words("Launch PulseCRM today! It's fast.")
        self.assertIn("launch", tokens)
        self.assertIn("pulsecrm", tokens)
        self.assertEqual(tokenize_words(""), [])

    def test_split_sentences(self) -> None:
        sentences = split_sentences("First sentence. Second sentence! Third one?")
        self.assertEqual(len(sentences), 3)
        self.assertEqual(split_sentences(""), [])

    def test_extract_keywords_normal_and_edge_cases(self) -> None:
        text = (
            "Email automation saves marketing teams hours. "
            "Marketing automation improves email engagement and team productivity."
        )
        keywords = extract_keywords(text, top_n=3)
        self.assertEqual(len(keywords), 3)
        self.assertIn("marketing", keywords)
        self.assertIn("automation", keywords)

        self.assertEqual(extract_keywords("", top_n=3), [])
        self.assertEqual(extract_keywords("the and or of", top_n=3), [])
        self.assertEqual(extract_keywords(text, top_n=0), [])

    def test_analyze_readability_and_length(self) -> None:
        empty_stats = analyze_readability_and_length("")
        self.assertEqual(empty_stats["word_count"], 0)
        self.assertEqual(empty_stats["readability_level"], "Empty")

        easy_text = "Hi Sarah. Our tool saves time. Try it today."
        easy_stats = analyze_readability_and_length(easy_text)
        self.assertGreater(easy_stats["word_count"], 0)
        self.assertEqual(easy_stats["sentence_count"], 3)
        self.assertEqual(easy_stats["readability_level"], "Easy")

    def test_sentiment_and_resource_check_never_crash(self) -> None:
        resources = check_nltk_resources(download_if_missing=False)
        self.assertIn("nltk_installed", resources)

        empty_sent = analyze_sentiment("")
        self.assertEqual(empty_sent["label"], "Neutral")

        normal_sent = analyze_sentiment("We are excited to share great results!")
        self.assertIn(normal_sent["label"], ("Positive", "Neutral", "Negative"))

    def test_vader_zip_resource_detection(self) -> None:
        if not nlp_engine.NLTK_INSTALLED:
            self.skipTest("NLTK is not installed in this environment.")

        def fake_find(resource_path: str) -> str:
            if resource_path == "sentiment/vader_lexicon.zip/vader_lexicon/vader_lexicon.txt":
                return "mock://vader_lexicon.txt"
            raise LookupError(resource_path)

        with patch.object(nlp_engine.nltk.data, "find", side_effect=fake_find):
            resources = check_nltk_resources(download_if_missing=False)
            self.assertTrue(resources["vader_lexicon"])

    def test_vader_sentiment_analyzer_path(self) -> None:
        mock_analyzer = MagicMock()
        mock_analyzer.polarity_scores.return_value = {"compound": 0.72}

        with (
            patch.object(nlp_engine, "NLTK_INSTALLED", True),
            patch.object(nlp_engine, "SentimentIntensityAnalyzer", return_value=mock_analyzer),
        ):
            result = analyze_sentiment("We are thrilled to launch this!")
            self.assertEqual(result["label"], "Positive")
            self.assertEqual(result["compound"], 0.72)
            self.assertEqual(result["method"], "nltk_vader")

    def test_nltk_fallbacks_on_lookup_permission_and_os_errors(self) -> None:
        for exc in (
            LookupError("missing corpus"),
            PermissionError(13, "Permission denied"),
            OSError("disk read error"),
        ):
            mock_sw = MagicMock()
            mock_sw.words.side_effect = exc
            with (
                patch.object(nlp_engine, "NLTK_INSTALLED", True),
                patch.object(nlp_engine, "word_tokenize", side_effect=exc),
                patch.object(nlp_engine, "sent_tokenize", side_effect=exc),
                patch.object(nlp_engine, "nltk_stopwords", new=mock_sw),
                patch.object(nlp_engine, "SentimentIntensityAnalyzer", side_effect=exc),
            ):
                tokens = tokenize_words("Launch PulseCRM today!")
                self.assertIn("launch", tokens)
                sentences = split_sentences("First sentence. Second sentence!")
                self.assertEqual(len(sentences), 2)
                sw = get_stopwords()
                self.assertIn("the", sw)
                sent = analyze_sentiment("Great product!")
                self.assertEqual(sent["method"], "fallback")


if __name__ == "__main__":
    unittest.main()
