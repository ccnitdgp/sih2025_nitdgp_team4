"""
Bayesian Risk Assessment Engine (Layer 2)
Implements Bayesian belief network for outbreak probability calculation

Based on: "Bayesian Belief Networks for Dengue Risk Assessment"
Formula: P(Outbreak | Evidence) = P(Evidence | Outbreak) × P(Outbreak) / P(Evidence)
"""

import os
import sys
from typing import Dict, Optional, List
from datetime import datetime
import math

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class BayesianEngine:
    """
    Calculates outbreak probability using Bayesian inference
    """
    
    def __init__(self):
        """Initialize the Bayesian engine"""
        # Base disease priors (can be overridden by metadata)
        self.default_priors = {
            "baseline": 0.10,           # Default 10% base rate
            "endemic_multiplier": 1.5,   # 1.5x if disease is endemic to region
            "seasonal_multiplier": 2.0,  # 2.0x during high season
        }
    
    def calculate_outbreak_probability(
        self,
        disease_metadata: Dict,
        signal_data: Dict,
        location: str,
        current_date: datetime = None
    ) -> Dict:
        """
        Calculate probability of real outbreak using Bayesian inference
        
        P(Outbreak | Evidence) = P(Evidence | Outbreak) × P(Outbreak) / P(Evidence)
        
        Args:
            disease_metadata: Disease metadata (CFR, R0, seasonal patterns, etc.)
            signal_data: Signal information (case_count, severity, etc.)
            location: Location name
            current_date: Current date for seasonal calculation
            
        Returns:
            Dictionary with probability breakdown
        """
        current_date = current_date or datetime.now()
        
        # Step 1: Calculate Prior P(Outbreak)
        prior = self._calculate_prior(disease_metadata, location, current_date)
        
        # Step 2: Calculate Likelihood P(Evidence | Outbreak)
        likelihood = self._calculate_likelihood(
            signal_data,
            disease_metadata,
            location
        )
        
        # Step 3: Calculate Posterior (simplified Bayes)
        # P(E) is normalization constant, simplified here
        posterior = self._calculate_posterior(prior, likelihood)
        
        return {
            "outbreak_probability": round(posterior, 4),
            "breakdown": {
                "prior": round(prior, 4),
                "likelihood": round(likelihood, 4),
                "seasonal_factor": self._get_seasonal_factor(disease_metadata, current_date),
                "endemic_factor": self._is_endemic(disease_metadata, location)
            }
        }
    
    def _calculate_prior(
        self,
        disease_metadata: Dict,
        location: str,
        current_date: datetime
    ) -> float:
        """
        Calculate prior probability P(Outbreak)
        
        Prior = base_rate × seasonal_factor × endemic_factor
        
        Args:
            disease_metadata: Disease metadata
            location: Location name
            current_date: Current date
            
        Returns:
            Prior probability (0.0-1.0)
        """
        # Start with baseline
        base_rate = self.default_priors["baseline"]
        
        # Apply seasonal factor
        seasonal_factor = self._get_seasonal_factor(disease_metadata, current_date)
        
        # Apply endemic factor
        endemic_factor = 1.0
        if self._is_endemic(disease_metadata, location):
            endemic_factor = self.default_priors["endemic_multiplier"]
        
        # Calculate prior
        prior = base_rate * seasonal_factor * endemic_factor
        
        # Cap at reasonable maximum (0.5 = 50% prior probability)
        return min(prior, 0.5)
    
    def _get_seasonal_factor(
        self,
        disease_metadata: Dict,
        current_date: datetime
    ) -> float:
        """
        Get seasonal multiplier based on current month
        
        Args:
            disease_metadata: Disease metadata with seasonal_months
            current_date: Current date
            
        Returns:
            Seasonal multiplier (1.0 = normal, 2.0 = high season)
        """
        seasonal_months = disease_metadata.get('seasonal_months', [])
        
        if not seasonal_months:
            return 1.0
        
        current_month = current_date.month
        
        if current_month in seasonal_months:
            return self.default_priors["seasonal_multiplier"]
        
        return 1.0
    
    def _is_endemic(self, disease_metadata: Dict, location: str) -> bool:
        """
        Check if disease is endemic to this location
        
        Args:
            disease_metadata: Disease metadata with endemic_regions
            location: Location name
            
        Returns:
            True if endemic
        """
        endemic_regions = disease_metadata.get('endemic_regions', [])
        
        if not endemic_regions:
            return False
        
        # Check if location matches any endemic region
        location_lower = location.lower()
        for region in endemic_regions:
            if region.lower() in location_lower or location_lower in region.lower():
                return True
        
        return False
    
    def _calculate_likelihood(
        self,
        signal_data: Dict,
        disease_metadata: Dict,
        location: str
    ) -> float:
        """
        Calculate likelihood P(Evidence | Outbreak)
        
        How probable is this evidence if a real outbreak is happening?
        
        Factors:
        - Case count (more cases = higher likelihood)
        - Deaths reported (deaths increase likelihood)
        - Spatial concentration (cases in one area vs scattered)
        - Growth rate (if available)
        - Credibility of report
        
        Args:
            signal_data: Signal information
            disease_metadata: Disease metadata
            location: Location
            
        Returns:
            Likelihood (0.0-1.0)
        """
        likelihood = 0.0
        
        # Factor 1: Case count contribution
        case_count = signal_data.get('case_count', 0) or 0
        
        if case_count >= 100:
            case_contribution = 0.85  # Very high likelihood
        elif case_count >= 50:
            case_contribution = 0.70
        elif case_count >= 10:
            case_contribution = 0.50
        elif case_count > 0:
            case_contribution = 0.30
        else:
            case_contribution = 0.20  # No count, but reported
        
        likelihood += case_contribution * 0.40  # 40% weight
        
        # Factor 2: Death count contribution
        death_count = signal_data.get('death_count', 0) or 0
        
        if death_count > 0:
            # Deaths significantly increase likelihood
            death_contribution = min(0.15, math.log10(death_count + 1) / 10)
            likelihood += death_contribution
        
        # Factor 3: Severity alignment
        severity = signal_data.get('severity', 'medium')
        severity_scores = {
            'critical': 0.20,
            'high': 0.15,
            'medium': 0.10,
            'low': 0.05
        }
        likelihood += severity_scores.get(severity, 0.10)
        
        # Factor 4: Status confirmation
        status = signal_data.get('status', 'suspected')
        status_scores = {
            'ongoing': 0.15,
            'confirmed': 0.12,
            'suspected': 0.05,
            'contained': 0.03
        }
        likelihood += status_scores.get(status, 0.05)
        
        # Factor 5: Credibility boost
        credibility = signal_data.get('credibility_score', 0.5)
        likelihood += credibility * 0.10  # Up to 10% boost from credibility
        
        # Normalize to 0-1 range
        return min(likelihood, 1.0)
    
    def _calculate_posterior(self, prior: float, likelihood: float) -> float:
        """
        Calculate posterior probability using Bayes theorem
        
        Simplified: P(Outbreak | Evidence) = Prior × Likelihood / Normalization
        
        Args:
            prior: Prior probability
            likelihood: Likelihood of evidence
            
        Returns:
            Posterior probability (0.0-1.0)
        """
        # Simplified Bayesian update
        # Normalization constant approximated
        posterior = (likelihood * prior) / (likelihood * prior + (1 - likelihood) * (1 - prior))
        
        return min(posterior, 1.0)
    
    def get_outbreak_classification(self, probability: float) -> str:
        """
        Classify outbreak probability
        
        Args:
            probability: Outbreak probability (0.0-1.0)
            
        Returns:
            Classification string
        """
        if probability >= 0.75:
            return "Very Likely Outbreak"
        elif probability >= 0.50:
            return "Likely Outbreak"
        elif probability >= 0.30:
            return "Possible Outbreak"
        elif probability >= 0.15:
            return "Unlikely Outbreak"
        else:
            return "Very Unlikely Outbreak"


def get_bayesian_engine() -> BayesianEngine:
    """Get a BayesianEngine instance"""
    return BayesianEngine()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    from datetime import datetime
    
    print("=" * 60)
    print("Bayesian Risk Assessment Engine Test")
    print("=" * 60)
    print()
    
    engine = BayesianEngine()
    
    # Test scenarios
    test_cases = [
        {
            "name": "High probability: Cholera in endemic region during monsoon",
            "disease_metadata": {
                "cfr": 0.01,
                "r0_min": 1.1,
                "r0_max": 2.5,
                "seasonal_months": [6, 7, 8, 9],  # June-September (monsoon)
                "endemic_regions": ["South Asia", "Africa", "India"]
            },
            "signal_data": {
                "case_count": 250,
                "death_count": 15,
                "severity": "high",
                "status": "ongoing",
                "credibility_score": 0.85
            },
            "location": "Lagos, Nigeria",
            "date": datetime(2024, 8, 15)  # August (monsoon season)
        },
        {
            "name": "Medium probability: Dengue in non-endemic region",
            "disease_metadata": {
                "cfr": 0.01,
                "r0_min": 1.5,
                "r0_max": 3.0,
                "seasonal_months": [7, 8, 9, 10],
                "endemic_regions": ["Southeast Asia", "South America"]
            },
            "signal_data": {
                "case_count": 50,
                "death_count": 2,
                "severity": "medium",
                "status": "confirmed",
                "credibility_score": 0.75
            },
            "location": "New York, USA",
            "date": datetime(2024, 9, 1)
        },
        {
            "name": "Low probability: Symptom description, single case",
            "disease_metadata": {
                "seasonal_months": [],
                "endemic_regions": []
            },
            "signal_data": {
                "case_count": 1,
                "death_count": None,
                "severity": "medium",
                "status": "suspected",
                "credibility_score": 0.60
            },
            "location": "Maharashtra, India",
            "date": datetime(2024, 12, 8)
        },
        {
            "name": "Very high probability: Major outbreak, high case count",
            "disease_metadata": {
                "cfr": 0.02,
                "r0_min": 2.0,
                "r0_max": 4.0,
                "seasonal_months": [12, 1, 2],  # Winter
                "endemic_regions": ["Global"]
            },
            "signal_data": {
                "case_count": 5000,
                "death_count": 100,
                "severity": "critical",
                "status": "ongoing",
                "credibility_score": 0.95
            },
            "location": "Global",
            "date": datetime(2024, 1, 15)  # January (winter)
        }
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\nTest {i}: {test['name']}")
        print("-" * 50)
        
        result = engine.calculate_outbreak_probability(
            disease_metadata=test["disease_metadata"],
            signal_data=test["signal_data"],
            location=test["location"],
            current_date=test["date"]
        )
        
        print(f"Outbreak Probability: {result['outbreak_probability']:.4f} ({result['outbreak_probability']*100:.1f}%)")
        print(f"Classification: {engine.get_outbreak_classification(result['outbreak_probability'])}")
        print(f"\nBreakdown:")
        print(f"  Prior:           {result['breakdown']['prior']:.4f}")
        print(f"  Likelihood:      {result['breakdown']['likelihood']:.4f}")
        print(f"  Seasonal Factor: {result['breakdown']['seasonal_factor']:.2f}x")
        print(f"  Endemic:         {'Yes' if result['breakdown']['endemic_factor'] else 'No'}")
    
    print()
    print("=" * 60)
    print("Test Complete")
    print("=" * 60)
