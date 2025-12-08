"""
Scoring Engine (Enhanced with MCDA/AHP - Layer 3)
Calculates and updates disease risk scores using Multi-Criteria Decision Analysis

This engine implements:
1. MCDA/AHP weighted risk scoring (4 criteria)
2. Integration with Bayesian and Credibility engines
3. Time decay when no new signals are found
4. Score history tracking for auditing

Based on: INFORM Epidemic Risk Index + WHO RRA Framework
"""

import os
import sys
import math
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from uuid import UUID

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import DECAY_DAYS, DECAY_RATE


# Score classification ranges
SCORE_CLASSIFICATIONS = {
    "baseline": (0.0, 0.1),
    "unverified_signal": (0.1, 0.4),
    "probable_event": (0.4, 0.8),
    "confirmed_outbreak": (0.8, 1.0)
}


class ScoringEngine:
    """
    Calculates and manages disease risk scores using MCDA/AHP methodology
    
    MCDA Criteria (Analytical Hierarchy Process):
    1. Outbreak Probability (40%) - from Bayesian engine
    2. Disease Severity (30%) - from CFR, R0, transmissibility
    3. Population Impact (20%) - population density, healthcare capacity
    4. Signal Quality (10%) - from credibility engine
    
    Plus:
    - Phase-aware time decay
    - Spatial clustering bonus
    """
    
    def __init__(self, decay_days: int = None, decay_rate: float = None):
        """
        Initialize the scoring engine
        
        Args:
            decay_days: Number of days between decay applications
            decay_rate: Rate of decay (0.0-1.0, default 0.10 = 10%)
        """
        self.decay_days = decay_days or DECAY_DAYS
        self.decay_rate = decay_rate or DECAY_RATE
        
        # MCDA/AHP Weights (sum to 1.0)
        self.mcda_weights = {
            "outbreak_probability": 0.40,  # Most important
            "disease_severity": 0.30,      # Disease characteristics
            "population_impact": 0.20,     # Affected population
            "signal_quality": 0.10         # Information quality
        }
        
        # Severity weights (based on WHO RRA framework)
        self.severity_weights = {
            "low": 0.08,
            "medium": 0.15,
            "high": 0.30,
            "critical": 0.50
        }
        
        # Status weights (confidence multipliers)
        self.status_weights = {
            "suspected": 0.6,      # Unconfirmed reports
            "confirmed": 1.0,      # Official confirmation
            "ongoing": 1.3,        # Active outbreak
            "contained": 0.4       # Under control
        }
        
        # Baseline disease priors (can be expanded per disease)
        self.disease_priors = {
            "seasonal_high": 0.20,  # High season for disease
            "seasonal_low": 0.05,   # Low season
            "endemic": 0.15,        # Endemic regions
            "default": 0.10         # Default baseline
        }
    
    # ========================================================================
    # MCDA/AHP Final Risk Score Calculation (NEW - Layer 3)
    # ========================================================================
    
    def calculate_final_risk_score(
        self,
        outbreak_probability: float,
        disease_severity: float,
        population_impact: float,
        signal_quality: float,
        spatial_cluster_bonus: float = 0.0
    ) -> Dict:
        """
        Calculate final risk score using MCDA weighted combination
        
        Formula:
        risk = (outbreak_prob × 0.40) + (severity × 0.30) + 
               (impact × 0.20) + (quality × 0.10)
        
        Then apply spatial clustering bonus
        
        Args:
            outbreak_probability: From Bayesian engine (0.0-1.0)
            disease_severity: From CFR/R0/transmissibility (0.0-1.0)
            population_impact: Population factors (0.0-1.0)
            signal_quality: From credibility engine (0.0-1.0)
            spatial_cluster_bonus: Bonus from clustering (0.0-0.15)
            
        Returns:
            Dictionary with final score and breakdown
        """
        # Calculate base MCDA score
        base_score = (
            outbreak_probability * self.mcda_weights["outbreak_probability"] +
            disease_severity * self.mcda_weights["disease_severity"] +
            population_impact * self.mcda_weights["population_impact"] +
            signal_quality * self.mcda_weights["signal_quality"]
        )
        
        # Apply spatial clustering bonus
        final_score = min(1.0, base_score * (1.0 + spatial_cluster_bonus))
        
        return {
            "final_score": round(final_score, 4),
            "base_score": round(base_score, 4),
            "breakdown": {
                "outbreak_probability": round(outbreak_probability, 4),
                "disease_severity": round(disease_severity, 4),
                "population_impact": round(population_impact, 4),
                "signal_quality": round(signal_quality, 4),
                "spatial_cluster_bonus": round(spatial_cluster_bonus, 4)
            },
            "weights": self.mcda_weights
        }
    
    def calculate_disease_severity_score(
        self,
        disease_metadata: Dict
    ) -> float:
        """
        Calculate disease severity score from metadata
        
        Formula: (CFR/max_cfr × 0.5) + (R0/max_r0 × 0.3) + (transmissibility × 0.2)
        
        Args:
            disease_metadata: Disease metadata (CFR, R0, transmissibility)
            
        Returns:
            Severity score (0.0-1.0)
        """
        # Default values if metadata not available
        cfr = disease_metadata.get('cfr', 0.01) or 0.01
        r0_min = disease_metadata.get('r0_min', 1.0) or 1.0
        r0_max = disease_metadata.get('r0_max', 2.0) or 2.0
        transmissibility = disease_metadata.get('transmissibility', 0.5) or 0.5
        
        # Calculate average R0
        r0_avg = (r0_min + r0_max) / 2.0
        
        # Normalize components (using reasonable maximums)
        max_cfr = 0.50  # 50% CFR is extremely high
        max_r0 = 10.0   # R0 of 10 is very high (measles-level)
        
        cfr_component = min(cfr / max_cfr, 1.0) * 0.5
        r0_component = min(r0_avg / max_r0, 1.0) * 0.3
        trans_component = transmissibility * 0.2
        
        severity_score = cfr_component + r0_component + trans_component
        
        return min(severity_score, 1.0)
    
    def calculate_population_impact_score(
        self,
        location: str = "",
        case_count: Optional[int] = None
    ) -> float:
        """
        Calculate population impact score
        
        Factors:
        - Population density (estimated from location type)
        - Healthcare capacity (estimated from region)
        - Case count magnitude
        
        Args:
            location: Location name
            case_count: Number of cases
            
        Returns:
            Impact score (0.0-1.0)
        """
        impact = 0.5  # Default baseline
        
        # Estimate population density from location
        location_lower = location.lower()
        
        if any(city in location_lower for city in ['city', 'urban', 'metro', 'mumbai', 'delhi', 'lagos', 'dhaka']):
            density_factor = 0.8  # Urban area
        elif any(term in location_lower for term in ['rural', 'village']):
            density_factor = 0.3  # Rural area
        else:
            density_factor = 0.5  # Unknown/mixed
        
        # Estimate healthcare capacity from region
        if any(region in location_lower for region in ['usa', 'uk', 'europe', 'japan', 'singapore']):
            healthcare_factor = 0.9  # Good healthcare
        elif any(region in location_lower for region in ['africa', 'south asia', 'southeast asia']):
            healthcare_factor = 0.4  # Limited healthcare
        else:
            healthcare_factor = 0.6  # Moderate healthcare
        
        # Case count magnitude
        if case_count and case_count > 0:
            if case_count >= 1000:
                case_factor = 1.0
            elif case_count >= 100:
                case_factor = 0.7
            elif case_count >= 10:
                case_factor = 0.4
            else:
                case_factor = 0.2
        else:
            case_factor = 0.3
        
        # Combine factors
        impact = (density_factor * 0.4 + (1.0 - healthcare_factor) * 0.3 + case_factor * 0.3)
        
        return min(impact, 1.0)
    
    # ========================================================================
    # Score Classification
    # ========================================================================
    
    def classify_score(self, score: float) -> str:
        """
        Classify a risk score into a category
        
        Args:
            score: Risk score (0.0-1.0)
            
        Returns:
            Classification string
        """
        if score >= 0.8:
            return "Confirmed Outbreak"
        elif score >= 0.4:
            return "Probable Event"
        elif score >= 0.1:
            return "Unverified Signal"
        else:
            return "Baseline"
    
    # ========================================================================
    # Score Increment
    # ========================================================================
    
    def calculate_signal_quality(
        self,
        case_count: Optional[int] = None,
        death_count: Optional[int] = None,
        has_location: bool = False,
        has_timeline: bool = False
    ) -> float:
        """
        Calculate signal quality based on information completeness
        
        Args:
            case_count: Number of cases reported
            death_count: Number of deaths reported
            has_location: Whether location is specified
            has_timeline: Whether timeline is mentioned
            
        Returns:
            Quality multiplier (0.5 - 1.0)
        """
        quality = 0.5  # Base quality
        
        # Information completeness bonuses
        if case_count is not None and case_count > 0:
            quality += 0.15
        if death_count is not None:
            quality += 0.15
        if has_location:
            quality += 0.10
        if has_timeline:
            quality += 0.10
        
        return min(quality, 1.0)
    
    def calculate_score_increment(
        self,
        current_score: float,
        severity: str,
        status: str,
        source_credibility: int,
        case_count: Optional[int] = None,
        death_count: Optional[int] = None,
        has_location: bool = True,
        has_timeline: bool = False
    ) -> float:
        """
        Calculate new risk score using improved Bayesian-inspired method
        
        Method combines:
        1. Source credibility (from verified RSS feeds)
        2. Signal quality (information completeness)
        3. Severity assessment (WHO framework)
        4. Case/death counts (logarithmic scaling)
        
        Research basis:
        - Bayesian belief networks for disease risk
        - WHO Rapid Risk Assessment framework
        - EWMA for temporal weighting
        
        Args:
            current_score: Current disease risk score
            severity: Signal severity (low/medium/high/critical)
            status: Signal status (suspected/confirmed/ongoing/contained)
            source_credibility: Source credibility from RSS feed (0-100)
            case_count: Number of reported cases
            death_count: Number of reported deaths
            has_location: Whether location is specified
            has_timeline: Whether timeline is mentioned
            
        Returns:
            New risk score (0.0-1.0)
        """
        # Step 1: Calculate signal quality (completeness)
        quality = self.calculate_signal_quality(
            case_count, death_count, has_location, has_timeline
        )
        
        # Step 2: Get severity and status weights
        severity_weight = self.severity_weights.get(severity, 0.08)
        status_weight = self.status_weights.get(status, 0.6)
        
        # Step 3: Source credibility factor (already verified, just normalize)
        credibility_factor = source_credibility / 100.0
        
        # Step 4: Calculate base risk increment
        # Formula: severity × status × credibility × quality
        base_increment = severity_weight * status_weight * credibility_factor * quality
        
        # Step 5: Evidence strength from case counts (logarithmic scale)
        evidence_boost = 0.0
        
        if case_count and case_count > 0:
            # Logarithmic scaling: 10 cases = ~0.05, 100 cases = ~0.10, 1000 cases = ~0.15
            case_boost = min(0.20, (math.log10(case_count) / 4.0) * 0.20)
            evidence_boost += case_boost
        
        if death_count and death_count > 0:
            # Deaths are more significant indicator
            death_boost = min(0.25, (math.log10(death_count + 1) / 3.0) * 0.25)
            evidence_boost += death_boost
        
        # Step 6: Combine increments
        total_increment = base_increment + evidence_boost
        
        # Step 7: Apply to current score with diminishing returns
        # As score gets higher, increments have less effect (prevent saturation)
        if current_score > 0.7:
            # Diminishing returns for high scores
            total_increment *= (1.0 - current_score) * 1.5
        
        new_score = min(1.0, current_score + total_increment)
        
        return round(new_score, 4)
    
    # ========================================================================
    # Time Decay
    # ========================================================================
    
    def detect_outbreak_phase(
        self,
        recent_signals: List[Dict] = None,
        days_since_signal: int = 0
    ) -> str:
        """
        Detect the current phase of an outbreak for adaptive decay
        
        Phases:
        - growth: Cases increasing
        - peak: Cases plateauing
        - decline: Cases decreasing
        - contained: No new signals for extended period
        
        Args:
            recent_signals: List of recent signals (last 30 days)
            days_since_signal: Days since last signal
            
        Returns:
            Phase string
        """
        # Simple heuristic-based phase detection
        if days_since_signal > 21:
            return "contained"
        
        if recent_signals and len(recent_signals) >= 3:
            # Check if case counts are increasing (growth)
            recent_cases = [s.get('case_count', 0) or 0 for s in recent_signals[-3:]]
            if recent_cases[0] < recent_cases[1] < recent_cases[2]:
                return "growth"
            # Check if decreasing (decline)
            elif recent_cases[0] > recent_cases[1] > recent_cases[2]:
                return "decline"
            else:
                return "peak"
        
        # Default to decline if not enough data
        return "decline"
    
    def apply_time_decay(
        self,
        current_score: float,
        last_signal_at: Optional[datetime],
        current_time: datetime = None,
        recent_signals: List[Dict] = None
    ) -> float:
        """
        Apply phase-aware time decay to disease score
        
        Based on EWMA (Exponentially Weighted Moving Average) used by CDC
        Decay rate varies by outbreak phase for more intelligent scoring
        
        Research basis: CDC's NSSP syndromic surveillance system
        
        Args:
            current_score: Current disease risk score
            last_signal_at: Timestamp of last signal
            current_time: Current time (defaults to now)
            recent_signals: Recent signals for phase detection
            
        Returns:
            Decayed risk score
        """
        if current_score <= 0:
            return 0.0
        
        if last_signal_at is None:
            return current_score
        
        current_time = current_time or datetime.now()
        
        # Handle timezone-aware datetimes
        if last_signal_at.tzinfo is not None and current_time.tzinfo is None:
            from datetime import timezone
            current_time = current_time.replace(tzinfo=timezone.utc)
        
        # Calculate days since last signal
        delta = current_time - last_signal_at
        days_since_signal = delta.days
        
        # Calculate decay periods
        decay_periods = days_since_signal // self.decay_days
        
        if decay_periods <= 0:
            return current_score
        
        # Detect outbreak phase for adaptive decay
        phase = self.detect_outbreak_phase(recent_signals, days_since_signal)
        
        # Phase-specific decay rates (research-based)
        phase_multipliers = {
            "growth": 0.0,      # No decay during growth
            "peak": 0.5,        # Slow decay (5% per period)
            "decline": 1.0,     # Normal decay (10% per period)
            "contained": 2.5    # Fast decay (25% per period)
        }
        
        adjusted_decay_rate = self.decay_rate * phase_multipliers.get(phase, 1.0)
        
        # Apply exponential decay
        decay_multiplier = (1 - adjusted_decay_rate) ** decay_periods
        new_score = current_score * decay_multiplier
        
        # Floor very small values to 0
        if new_score < 0.001:
            return 0.0
        
        return round(new_score, 4)
    
    def calculate_decay_preview(
        self,
        current_score: float,
        days_ahead: int = 30
    ) -> List[Dict]:
        """
        Preview how a score will decay over time
        
        Args:
            current_score: Current risk score
            days_ahead: Number of days to preview
            
        Returns:
            List of {day, score, classification} dictionaries
        """
        preview = []
        score = current_score
        
        for day in range(0, days_ahead + 1, self.decay_days):
            classification = self.classify_score(score)
            preview.append({
                "day": day,
                "score": round(score, 4),
                "classification": classification
            })
            
            # Apply one decay period
            score = score * (1 - self.decay_rate)
            if score < 0.001:
                break
        
        return preview
    
    # ========================================================================
    # Database Operations
    # ========================================================================
    
    def update_disease_score(
        self,
        disease_id: UUID,
        new_score: float,
        signal_id: Optional[UUID] = None,
        reason: str = "signal_detected"
    ) -> bool:
        """
        Update a disease's risk score in the database
        
        Args:
            disease_id: Disease UUID
            new_score: New risk score
            signal_id: Related news signal ID (if applicable)
            reason: Reason for change ('signal_detected' or 'time_decay')
            
        Returns:
            True if successful
        """
        from models.database import get_db_client
        
        db = get_db_client()
        
        # Get current disease
        disease = db.get_disease_by_id(disease_id)
        if not disease:
            print(f"Disease not found: {disease_id}")
            return False
        
        old_score = disease.get('risk_score', 0.0)
        
        # Update the disease score
        now = datetime.now()
        update_data = {
            "risk_score": new_score
        }
        
        if reason == "signal_detected":
            update_data["last_signal_at"] = now.isoformat()
        
        db.client.table("diseases").update(update_data).eq("id", str(disease_id)).execute()
        
        # Record in score history
        history = {
            "disease_id": str(disease_id),
            "old_score": old_score,
            "new_score": new_score,
            "change_reason": reason,
            "signal_id": str(signal_id) if signal_id else None
        }
        db.insert_score_history(history)
        
        return True
    
    def apply_decay_to_all_diseases(self) -> Dict:
        """
        Apply time decay to all diseases with risk_score > 0
        
        Returns:
            Summary of decay application
        """
        from models.database import get_db_client
        
        db = get_db_client()
        
        # Get diseases that need decay
        diseases = db.get_diseases_for_decay()
        
        summary = {
            "total_checked": len(diseases),
            "decayed": 0,
            "unchanged": 0,
            "zeroed": 0
        }
        
        current_time = datetime.now()
        
        for disease in diseases:
            disease_id = disease.get('id')
            current_score = disease.get('risk_score', 0.0)
            last_signal = disease.get('last_signal_at')
            
            if current_score <= 0:
                summary["unchanged"] += 1
                continue
            
            # Parse last_signal_at
            if last_signal and isinstance(last_signal, str):
                try:
                    from dateutil import parser
                    last_signal = parser.parse(last_signal)
                except:
                    last_signal = None
            
            # Calculate decayed score
            new_score = self.apply_time_decay(current_score, last_signal, current_time)
            
            if new_score != current_score:
                # Update in database
                self.update_disease_score(
                    UUID(disease_id),
                    new_score,
                    reason="time_decay"
                )
                
                if new_score == 0:
                    summary["zeroed"] += 1
                else:
                    summary["decayed"] += 1
            else:
                summary["unchanged"] += 1
        
        return summary


def get_scoring_engine() -> ScoringEngine:
    """Get a ScoringEngine instance"""
    return ScoringEngine()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Scoring Engine Test")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    engine = ScoringEngine()
    
    # Test score increment
    print("Testing score increment:")
    print("-" * 50)
    
    test_cases = [
        {"severity": "low", "status": "suspected", "credibility": 80, "cases": None, "deaths": None},
        {"severity": "medium", "status": "confirmed", "credibility": 95, "cases": 50, "deaths": 2},
        {"severity": "high", "status": "ongoing", "credibility": 98, "cases": 500, "deaths": 25},
        {"severity": "critical", "status": "ongoing", "credibility": 98, "cases": 5000, "deaths": 200},
    ]
    
    current_score = 0.0
    for test in test_cases:
        new_score = engine.calculate_score_increment(
            current_score,
            test["severity"],
            test["status"],
            test["credibility"],
            test["cases"],
            test["deaths"]
        )
        classification = engine.classify_score(new_score)
        print(f"\n  Signal: {test['severity']}/{test['status']}, cred={test['credibility']}")
        print(f"  Cases: {test['cases']}, Deaths: {test['deaths']}")
        print(f"  Score: {current_score:.4f} -> {new_score:.4f} ({classification})")
        current_score = new_score
    
    # Test time decay
    print()
    print("\nTesting time decay:")
    print("-" * 50)
    
    initial_score = 0.8
    print(f"\nInitial score: {initial_score}")
    print(f"Decay rate: {engine.decay_rate * 100}% every {engine.decay_days} days")
    print()
    
    preview = engine.calculate_decay_preview(initial_score, days_ahead=30)
    for p in preview:
        print(f"  Day {p['day']:2d}: {p['score']:.4f} - {p['classification']}")
    
    # Test classification
    print()
    print("\nScore classifications:")
    print("-" * 50)
    
    test_scores = [0.05, 0.15, 0.35, 0.55, 0.75, 0.85, 0.95]
    for score in test_scores:
        classification = engine.classify_score(score)
        print(f"  {score:.2f} -> {classification}")
    
    print()
    print("=" * 60)
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
