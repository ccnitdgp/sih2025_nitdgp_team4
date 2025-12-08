"""
Credibility Scoring Engine (Layer 1)
Implements RELIANCE-inspired multi-factor credibility assessment

Based on: "RELIANCE: An Ensemble Learning System for News Credibility Assessment"
Factors: Source Authority (40%) + Corroboration (30%) + Completeness (20%) + History (10%)
"""

import os
import sys
from typing import Dict, Optional
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class CredibilityEngine:
    """
    Calculates credibility scores using multi-factor analysis
    """
    
    def __init__(self):
        """Initialize the credibility engine"""
        # Weights for each credibility factor (RELIANCE method)
        self.weights = {
            "source_authority": 0.40,     # Most important
            "corroboration": 0.30,        # Multi-source confirmation
            "completeness": 0.20,         # Information completeness
            "historical_accuracy": 0.10   # Source track record
        }
    
    def calculate_credibility(
        self,
        source_name: str,
        source_credibility: int,
        signal_data: Dict,
        corroboration_count: int = 1,
        historical_accuracy: float = 1.0
    ) -> Dict:
        """
        Calculate comprehensive credibility score
        
        Args:
            source_name: Name of the news source
            source_credibility: Source credibility from RSS feeds (0-100)
            signal_data: Dictionary with signal information (case_count, locations, etc.)
            corroboration_count: Number of sources reporting same outbreak
            historical_accuracy: Historical accuracy of this source (0.0-1.0)
            
        Returns:
            Dictionary with credibility breakdown
        """
        # Factor 1: Source Authority (normalize to 0-1)
        source_authority = source_credibility / 100.0
        
        # Factor 2: Corroboration Score
        corroboration_score = self._calculate_corroboration_score(corroboration_count)
        
        # Factor 3: Completeness Score
        completeness_score = self._calculate_completeness_score(signal_data)
        
        # Factor 4: Historical Accuracy
        # Already provided as 0-1 value
        
        # Calculate weighted final score
        final_credibility = (
            source_authority * self.weights["source_authority"] +
            corroboration_score * self.weights["corroboration"] +
            completeness_score * self.weights["completeness"] +
            historical_accuracy * self.weights["historical_accuracy"]
        )
        
        return {
            "final_credibility": round(final_credibility, 4),
            "breakdown": {
                "source_authority": round(source_authority, 4),
                "corroboration": round(corroboration_score, 4),
                "completeness": round(completeness_score, 4),
                "historical_accuracy": round(historical_accuracy, 4)
            },
            "source_name": source_name,
            "corroboration_count": corroboration_count
        }
    
    def _calculate_corroboration_score(self, count: int) -> float:
        """
        Calculate corroboration score based on number of sources
        
        Research shows:
        - 1 source: 50% reliability
        - 2-3 sources: 75% reliability
        - 4+ sources: 100% reliability
        
        Args:
            count: Number of sources reporting same event
            
        Returns:
            Corroboration score (0.0-1.0)
        """
        if count >= 4:
            return 1.0
        elif count == 3:
            return 0.75
        elif count == 2:
            return 0.75
        else:  # count == 1
            return 0.5
    
    def _calculate_completeness_score(self, signal_data: Dict) -> float:
        """
        Calculate information completeness score
        
        Completeness factors:
        - Has location: +0.25
        - Has case count: +0.25
        - Has death count: +0.25
        - Has timeline: +0.25
        
        Args:
            signal_data: Dictionary with signal information
            
        Returns:
            Completeness score (0.0-1.0)
        """
        score = 0.0
        
        # Check for location
        if signal_data.get('location_name') or signal_data.get('locations'):
            score += 0.25
        
        # Check for case count
        if signal_data.get('case_count') is not None and signal_data.get('case_count') > 0:
            score += 0.25
        
        # Check for death count (having data, even if 0, counts)
        if signal_data.get('death_count') is not None:
            score += 0.25
        
        # Check for timeline/time reference
        if signal_data.get('time_reference') or signal_data.get('published_at'):
            score += 0.25
        
        return score
    
    def get_credibility_classification(self, credibility_score: float) -> str:
        """
        Classify credibility score into categories
        
        Args:
            credibility_score: Credibility score (0.0-1.0)
            
        Returns:
            Classification string
        """
        if credibility_score >= 0.80:
            return "Highly Credible"
        elif credibility_score >= 0.60:
            return "Credible"
        elif credibility_score >= 0.40:
            return "Moderately Credible"
        elif credibility_score >= 0.20:
            return "Low Credibility"
        else:
            return "Very Low Credibility"


def get_credibility_engine() -> CredibilityEngine:
    """Get a CredibilityEngine instance"""
    return CredibilityEngine()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Credibility Engine Test")
    print("=" * 60)
    print()
    
    engine = CredibilityEngine()
    
    # Test scenarios
    test_cases = [
        {
            "name": "High credibility: WHO report with full data",
            "source_name": "WHO News",
            "source_credibility": 98,
            "signal_data": {
                "location_name": "Lagos, Nigeria",
                "case_count": 250,
                "death_count": 15,
                "time_reference": "past week"
            },
            "corroboration_count": 1
        },
        {
            "name": "Very high credibility: Multi-source corroborated",
            "source_name": "CDC",
            "source_credibility": 97,
            "signal_data": {
                "location_name": "Mumbai, India",
                "case_count": 500,
                "death_count": 25,
                "time_reference": "last 2 weeks"
            },
            "corroboration_count": 4
        },
        {
            "name": "Medium credibility: Single source, incomplete data",
            "source_name": "Local News",
            "source_credibility": 70,
            "signal_data": {
                "location_name": "City X",
                "case_count": None,
                "death_count": None,
                "time_reference": None
            },
            "corroboration_count": 1
        },
        {
            "name": "Web UI input: Symptom description",
            "source_name": "Web UI",
            "source_credibility": 80,
            "signal_data": {
                "location_name": "Maharashtra, India",
                "case_count": 1,
                "death_count": None,
                "time_reference": "3 days ago"
            },
            "corroboration_count": 1
        }
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test['name']}")
        print("-" * 50)
        
        result = engine.calculate_credibility(
            source_name=test["source_name"],
            source_credibility=test["source_credibility"],
            signal_data=test["signal_data"],
            corroboration_count=test["corroboration_count"]
        )
        
        print(f"Final Credibility: {result['final_credibility']:.4f}")
        print(f"Classification: {engine.get_credibility_classification(result['final_credibility'])}")
        print(f"\nBreakdown:")
        print(f"  Source Authority:     {result['breakdown']['source_authority']:.4f} (40%)")
        print(f"  Corroboration:        {result['breakdown']['corroboration']:.4f} (30%)")
        print(f"  Completeness:         {result['breakdown']['completeness']:.4f} (20%)")
        print(f"  Historical Accuracy:  {result['breakdown']['historical_accuracy']:.4f} (10%)")
        print(f"\nCorroboration: {result['corroboration_count']} source(s)")
    
    print()
    print("=" * 60)
    print("Test Complete")
    print("=" * 60)
