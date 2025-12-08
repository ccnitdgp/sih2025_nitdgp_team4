"""
Unit tests for the Disease Detection System engines

Run with: python -m pytest tests/test_engines.py -v
Or: python tests/test_engines.py (standalone)
"""

import os
import sys
import unittest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.schemas import (
    Article, Location, DiseaseSignal, ExtractionResult
)


class TestScoringEngine(unittest.TestCase):
    """Tests for the ScoringEngine"""
    
    def setUp(self):
        from engines.scoring import ScoringEngine
        self.engine = ScoringEngine(decay_days=3, decay_rate=0.10)
    
    def test_classify_score_baseline(self):
        """Test score classification - baseline"""
        self.assertEqual(self.engine.classify_score(0.0), "Baseline")
        self.assertEqual(self.engine.classify_score(0.05), "Baseline")
        self.assertEqual(self.engine.classify_score(0.09), "Baseline")
    
    def test_classify_score_unverified(self):
        """Test score classification - unverified signal"""
        self.assertEqual(self.engine.classify_score(0.1), "Unverified Signal")
        self.assertEqual(self.engine.classify_score(0.25), "Unverified Signal")
        self.assertEqual(self.engine.classify_score(0.39), "Unverified Signal")
    
    def test_classify_score_probable(self):
        """Test score classification - probable event"""
        self.assertEqual(self.engine.classify_score(0.4), "Probable Event")
        self.assertEqual(self.engine.classify_score(0.6), "Probable Event")
        self.assertEqual(self.engine.classify_score(0.79), "Probable Event")
    
    def test_classify_score_confirmed(self):
        """Test score classification - confirmed outbreak"""
        self.assertEqual(self.engine.classify_score(0.8), "Confirmed Outbreak")
        self.assertEqual(self.engine.classify_score(0.9), "Confirmed Outbreak")
        self.assertEqual(self.engine.classify_score(1.0), "Confirmed Outbreak")
    
    def test_score_increment_basic(self):
        """Test basic score increment"""
        new_score = self.engine.calculate_score_increment(
            current_score=0.0,
            severity="medium",
            status="confirmed",
            source_credibility=90
        )
        # medium (0.10) * confirmed (1.0) * cred (0.9) = 0.09
        self.assertAlmostEqual(new_score, 0.09, places=2)
    
    def test_score_increment_with_cases(self):
        """Test score increment with case count boost"""
        new_score = self.engine.calculate_score_increment(
            current_score=0.0,
            severity="high",
            status="ongoing",
            source_credibility=95,
            case_count=100
        )
        # Base: high (0.20) * ongoing (1.2) * cred (0.95) = 0.228
        # Case boost: min(0.15, log10(100) * 0.05) = min(0.15, 0.10) = 0.10
        # Total: 0.228 + 0.10 = 0.328
        self.assertGreater(new_score, 0.3)
    
    def test_score_increment_capped_at_one(self):
        """Test that score is capped at 1.0"""
        new_score = self.engine.calculate_score_increment(
            current_score=0.9,
            severity="critical",
            status="ongoing",
            source_credibility=100,
            case_count=10000,
            death_count=500
        )
        self.assertLessEqual(new_score, 1.0)
    
    def test_time_decay_no_change_if_recent(self):
        """Test that decay doesn't apply if signal is recent"""
        last_signal = datetime.now() - timedelta(days=1)
        decayed = self.engine.apply_time_decay(0.5, last_signal)
        self.assertEqual(decayed, 0.5)
    
    def test_time_decay_after_one_period(self):
        """Test decay after one period"""
        last_signal = datetime.now() - timedelta(days=4)
        decayed = self.engine.apply_time_decay(0.5, last_signal)
        # After 1 period: 0.5 * (1 - 0.1) = 0.45
        self.assertAlmostEqual(decayed, 0.45, places=2)
    
    def test_time_decay_after_multiple_periods(self):
        """Test decay after multiple periods"""
        last_signal = datetime.now() - timedelta(days=10)
        decayed = self.engine.apply_time_decay(0.5, last_signal)
        # After 3 periods: 0.5 * (0.9)^3 = 0.3645
        self.assertAlmostEqual(decayed, 0.3645, places=2)
    
    def test_time_decay_floors_small_values(self):
        """Test that very small values are floored to 0"""
        last_signal = datetime.now() - timedelta(days=100)
        decayed = self.engine.apply_time_decay(0.001, last_signal)
        self.assertEqual(decayed, 0.0)


class TestNormalizationEngine(unittest.TestCase):
    """Tests for the NormalizationEngine"""
    
    def setUp(self):
        from engines.normalization import NormalizationEngine
        self.engine = NormalizationEngine()
        
        # Mock disease data
        self.mock_diseases = [
            {"id": "1", "icd_code": "1A00", "title": "Cholera", "title_clean": "cholera"},
            {"id": "2", "icd_code": "1A07", "title": "Typhoid fever", "title_clean": "typhoid fever"},
            {"id": "3", "icd_code": "1A60", "title": "Dengue", "title_clean": "dengue"},
            {"id": "4", "icd_code": "1B00", "title": "Tuberculosis", "title_clean": "tuberculosis"},
        ]
        self.engine.disease_data = self.mock_diseases
        self.engine._build_disease_lookup()
    
    def test_exact_match(self):
        """Test exact disease name matching"""
        result = self.engine.normalize_disease("Cholera")
        self.assertIsNotNone(result)
        self.assertEqual(result["icd_code"], "1A00")
    
    def test_exact_match_case_insensitive(self):
        """Test case-insensitive matching"""
        result = self.engine.normalize_disease("CHOLERA")
        self.assertIsNotNone(result)
        self.assertEqual(result["icd_code"], "1A00")
    
    def test_alias_match(self):
        """Test matching via aliases"""
        result = self.engine.normalize_disease(
            "unknown_disease",
            aliases=["typhoid fever"]
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["icd_code"], "1A07")
    
    def test_fuzzy_match(self):
        """Test fuzzy matching"""
        result = self.engine.normalize_disease("tuberculoses")  # Typo
        self.assertIsNotNone(result)
        self.assertEqual(result["icd_code"], "1B00")
    
    def test_no_match(self):
        """Test no match found"""
        result = self.engine.normalize_disease("xyznotadisease123")
        self.assertIsNone(result)
    
    def test_search_diseases(self):
        """Test disease search functionality"""
        results = self.engine.search_diseases("fever", limit=5)
        self.assertGreater(len(results), 0)
        # Should find typhoid fever
        icd_codes = [r[0]["icd_code"] for r in results]
        self.assertIn("1A07", icd_codes)


class TestFeedFetcher(unittest.TestCase):
    """Tests for the FeedFetcher"""
    
    def setUp(self):
        from engines.feed_fetcher import FeedFetcher
        self.fetcher = FeedFetcher()
    
    def test_parse_entry_basic(self):
        """Test parsing a basic feed entry"""
        entry = {
            "link": "https://example.com/article",
            "title": "Test Article Title",
            "summary": "This is a test summary.",
            "published": "Mon, 01 Jan 2024 12:00:00 GMT"
        }
        
        article = self.fetcher._parse_entry(entry, "Test Source", 90)
        
        self.assertIsNotNone(article)
        self.assertEqual(article.url, "https://example.com/article")
        self.assertEqual(article.title, "Test Article Title")
        self.assertEqual(article.source_name, "Test Source")
        self.assertEqual(article.source_credibility, 90)
    
    def test_parse_entry_missing_url(self):
        """Test parsing entry without URL"""
        entry = {
            "title": "Test Article"
        }
        
        article = self.fetcher._parse_entry(entry, "Test", 80)
        self.assertIsNone(article)
    
    def test_parse_entry_html_cleanup(self):
        """Test HTML is stripped from summary"""
        entry = {
            "link": "https://example.com",
            "title": "Test",
            "summary": "<p>Test <b>content</b></p>"
        }
        
        article = self.fetcher._parse_entry(entry, "Test", 80)
        self.assertNotIn("<p>", article.summary)
        self.assertNotIn("<b>", article.summary)


class TestSchemas(unittest.TestCase):
    """Tests for Pydantic schemas"""
    
    def test_article_creation(self):
        """Test Article schema creation"""
        article = Article(
            url="https://example.com",
            title="Test Title",
            source_name="Test Source",
            source_credibility=85
        )
        self.assertEqual(article.url, "https://example.com")
        self.assertEqual(article.source_credibility, 85)
    
    def test_disease_signal_creation(self):
        """Test DiseaseSignal schema creation"""
        signal = DiseaseSignal(
            disease_name="Cholera",
            severity="high",
            status="confirmed"
        )
        self.assertEqual(signal.disease_name, "Cholera")
        self.assertEqual(signal.severity, "high")
        self.assertEqual(signal.case_count, None)
    
    def test_extraction_result_creation(self):
        """Test ExtractionResult schema creation"""
        result = ExtractionResult(
            is_health_related=True,
            signals=[
                DiseaseSignal(
                    disease_name="Test Disease",
                    severity="medium",
                    status="suspected"
                )
            ],
            confidence=0.85
        )
        self.assertTrue(result.is_health_related)
        self.assertEqual(len(result.signals), 1)
        self.assertEqual(result.confidence, 0.85)
    
    def test_location_creation(self):
        """Test Location schema creation"""
        location = Location(
            name="Lagos",
            type="city",
            country="Nigeria"
        )
        self.assertEqual(location.name, "Lagos")
        self.assertEqual(location.type, "city")


class TestIntegration(unittest.TestCase):
    """Integration tests (mock external services)"""
    
    @patch('engines.extraction.genai')
    def test_extraction_pipeline_mock(self, mock_genai):
        """Test extraction with mocked Gemini"""
        from engines.extraction import ExtractionEngine
        
        # Mock response
        mock_response = MagicMock()
        mock_response.text = '''
        {
            "is_health_related": true,
            "signals": [{
                "disease_name": "Cholera",
                "disease_aliases": [],
                "locations": [{"name": "Lagos", "type": "city", "country": "Nigeria"}],
                "severity": "high",
                "case_count": 100,
                "death_count": 5,
                "status": "ongoing",
                "time_reference": "past week",
                "key_phrases": ["outbreak"]
            }],
            "confidence": 0.9
        }
        '''
        
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_genai.Client.return_value = mock_client
        
        # Test
        engine = ExtractionEngine(api_key="test_key")
        article = Article(
            url="https://test.com",
            title="Cholera outbreak in Nigeria",
            summary="100 cases reported",
            source_name="Test",
            source_credibility=90
        )
        
        result = engine.extract_signals(article)
        
        self.assertTrue(result.is_health_related)
        self.assertEqual(len(result.signals), 1)
        self.assertEqual(result.signals[0].disease_name, "Cholera")


def run_tests():
    """Run all tests"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestScoringEngine))
    suite.addTests(loader.loadTestsFromTestCase(TestNormalizationEngine))
    suite.addTests(loader.loadTestsFromTestCase(TestFeedFetcher))
    suite.addTests(loader.loadTestsFromTestCase(TestSchemas))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    print("=" * 60)
    print("Disease Detection System - Unit Tests")
    print("=" * 60)
    print()
    
    success = run_tests()
    
    print()
    print("=" * 60)
    sys.exit(0 if success else 1)
