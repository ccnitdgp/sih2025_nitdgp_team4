"""
Detection Service - Service layer for disease detection system
Wraps detection_system engines and provides clean interface for FastAPI routes
"""
import os
import sys
import math
from datetime import datetime
from typing import Dict, List, Optional


class DetectionService:
    """Service class to manage detection engines and processing"""
    
    def __init__(self):
        self.validation_engine = None
        self.extraction_engine = None
        self.normalization_engine = None
        self.scoring_engine = None
        self.credibility_engine = None
        self.bayesian_engine = None
        self.clustering_engine = None
        self.db_client = None
        self.initialized = False
        self._engines_imported = False
    
    def _import_engines(self):
        """Lazy import of detection engines to avoid import conflicts"""
        if self._engines_imported:
            return
        
        # Add detection_system to path
        detection_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
            "detection_system"
        )
        if detection_path not in sys.path:
            sys.path.insert(0, detection_path)
        
        # Import engines (these will now find detection_system's modules)
        from engines.extraction import ExtractionEngine
        from engines.normalization import NormalizationEngine
        from engines.scoring import ScoringEngine
        from engines.credibility import CredibilityEngine
        from engines.bayesian import BayesianEngine
        from engines.clustering import ClusteringEngine
        from engines.validation import ValidationEngine
        from models.database import get_db_client
        
        # Store in instance for later use
        self.ExtractionEngine = ExtractionEngine
        self.NormalizationEngine = NormalizationEngine
        self.ScoringEngine = ScoringEngine
        self.CredibilityEngine = CredibilityEngine
        self.BayesianEngine = BayesianEngine
        self.ClusteringEngine = ClusteringEngine
        self.ValidationEngine = ValidationEngine
        self.get_db_client = get_db_client
        
        self._engines_imported = True
        
        # Get detection_path for CSV loading
        self.detection_path = detection_path
    
    def initialize(self):
        """Initialize all detection engines"""
        if self.initialized:
            return
        
        # Import engines first
        self._import_engines()
        
        print("Initializing disease detection system...")
        
        # Initialize validation engine (guardrails)
        self.validation_engine = self.ValidationEngine()
        print("✓ Validation engine loaded (guardrails)")
        
        # Initialize extraction engine
        self.extraction_engine = self.ExtractionEngine()
        print("✓ Extraction engine loaded")
        
        # Initialize normalization engine
        self.normalization_engine = self.NormalizationEngine()
        
        # Load diseases from CSV
        csv_path = os.path.join(self.detection_path, "data", "icd11_diseases.csv")
        
        if os.path.exists(csv_path):
            self.normalization_engine.load_diseases_from_csv(csv_path)
            print(f"✓ Normalization engine loaded with disease database")
        else:
            print("⚠ Disease CSV not found, normalization will be limited")
        
        # Initialize Layer 1: Credibility scoring
        self.credibility_engine = self.CredibilityEngine()
        print("✓ Layer 1: Credibility engine loaded")
        
        # Initialize Layer 2: Bayesian risk assessment
        self.bayesian_engine = self.BayesianEngine()
        print("✓ Layer 2: Bayesian engine loaded")
        
        # Initialize Layer 3: MCDA/AHP scoring
        self.scoring_engine = self.ScoringEngine()
        print("✓ Layer 3: MCDA/AHP scoring engine loaded")
        
        # Initialize Layer 5: Spatial clustering
        self.clustering_engine = self.ClusteringEngine()
        print("✓ Layer 5: Spatial clustering engine loaded")
        
        # Try to initialize database (optional)
        try:
            self.db_client = self.get_db_client()
            print("✓ Detection database connected")
        except Exception as e:
            print(f"⚠ Detection database not available: {e}")
            self.db_client = None
        
        self.initialized = True
        print("✓ Disease detection system initialized successfully!")
    
    def get_health_status(self) -> Dict:
        """Get health status of all engines"""
        return {
            "initialized": self.initialized,
            "engines": {
                "validation": self.validation_engine is not None,
                "validation_guardrails": self.validation_engine is not None,
                "extraction": self.extraction_engine is not None,
                "normalization": self.normalization_engine is not None,
                "layer_1_credibility": self.credibility_engine is not None,
                "layer_2_bayesian": self.bayesian_engine is not None,
                "layer_3_mcda": self.scoring_engine is not None,
                "layer_5_clustering": self.clustering_engine is not None,
                "database": self.db_client is not None
            }
        }
    
    def process_article(self, text: str, title: str = "", save_to_db: bool = False) -> Dict:
        """
        Process article text through full detection pipeline
        
        Args:
            text: Article text to analyze
            title: Optional article title
            save_to_db: Whether to save results to database
            
        Returns:
            Dict with processing results
        """
        if not self.initialized:
            raise RuntimeError("Detection service not initialized")
        
        start_time = datetime.now()
        saved_to_db = False
        
        # Helper to convert NaN to None
        def safe_get(d, key):
            if not d:
                return None
            val = d.get(key)
            if val is None or (isinstance(val, float) and math.isnan(val)):
                return None
            return val
        
        # Step 0: VALIDATION (Guardrails)
        validation_result = self.validation_engine.validate_input(text, title)
        
        if not validation_result["is_valid"]:
            raise ValueError(f"Invalid input: {validation_result['reason']}")
        
        # Step 1: Extract signals
        extraction_result = self.extraction_engine.extract_from_text(
            title=title or "User Input",
            content=text,
            source="API"
        )
        
        # Step 2: Process each signal through ALL 5 LAYERS
        diseases = []
        all_signals_data = []
        
        for signal in extraction_result.signals:
            # Normalize disease
            disease_match = self.normalization_engine.normalize_disease(
                signal.disease_name,
                signal.disease_aliases
            )
            
            # Normalize locations
            locations = []
            for loc in signal.locations:
                loc_result = self.normalization_engine.normalize_location(loc)
                locations.append({
                    "name": loc_result["name"],
                    "country": loc_result["country"],
                    "latitude": loc_result["latitude"],
                    "longitude": loc_result["longitude"]
                })
            
            # Get location name and coordinates for clustering
            location_name = locations[0]["name"] if locations else ""
            lat = locations[0]["latitude"] if locations else None
            lon = locations[0]["longitude"] if locations else None
            
            # LAYER 1: Calculate Credibility Score
            signal_data_for_credibility = {
                "location_name": location_name,
                "case_count": signal.case_count,
                "death_count": signal.death_count,
                "time_reference": signal.time_reference,
                "locations": locations
            }
            
            credibility_result = self.credibility_engine.calculate_credibility(
                source_name="API",
                source_credibility=80,
                signal_data=signal_data_for_credibility,
                corroboration_count=1
            )
            
            # LAYER 2: Calculate Outbreak Probability (Bayesian)
            disease_metadata = disease_match or {}
            signal_data_for_bayesian = {
                "case_count": signal.case_count,
                "death_count": signal.death_count,
                "severity": signal.severity,
                "status": signal.status,
                "credibility_score": credibility_result["final_credibility"]
            }
            
            bayesian_result = self.bayesian_engine.calculate_outbreak_probability(
                disease_metadata=disease_metadata,
                signal_data=signal_data_for_bayesian,
                location=location_name,
                current_date=datetime.now()
            )
            
            # LAYER 3: Calculate Disease Severity Score
            disease_severity = self.scoring_engine.calculate_disease_severity_score(disease_metadata)
            
            # Calculate Population Impact Score
            population_impact = self.scoring_engine.calculate_population_impact_score(
                location=location_name,
                case_count=signal.case_count
            )
            
            # Store signal data for clustering
            if lat and lon:
                all_signals_data.append({
                    "latitude": lat,
                    "longitude": lon,
                    "disease_name": signal.disease_name
                })
            
            # LAYER 3: Calculate Final Risk Score with MCDA
            mcda_result = self.scoring_engine.calculate_final_risk_score(
                outbreak_probability=bayesian_result["outbreak_probability"],
                disease_severity=disease_severity,
                population_impact=population_impact,
                signal_quality=credibility_result["final_credibility"],
                spatial_cluster_bonus=0.0
            )
            
            risk_score = mcda_result["final_score"]
            risk_classification = self.scoring_engine.classify_score(risk_score)
            
            # Score change tracking
            current_score = disease_match.get('risk_score', 0.0) if disease_match else 0.0
            if current_score > 0:
                score_change = f"{current_score:.4f} → {risk_score:.4f}"
            else:
                score_change = f"0.0000 → {risk_score:.4f}"
            
            # Build result with full breakdown
            disease_result = {
                "disease_name": signal.disease_name,
                "icd_code": safe_get(disease_match, "icd_code"),
                "icd_title": safe_get(disease_match, "title"),
                "matched": disease_match is not None,
                "severity": signal.severity,
                "status": signal.status,
                "case_count": signal.case_count,
                "death_count": signal.death_count,
                "locations": locations,
                "key_phrases": signal.key_phrases,
                "risk_score": risk_score,
                "risk_classification": risk_classification,
                "score_change": score_change,
                "risk_breakdown": {
                    "outbreak_probability": mcda_result["breakdown"]["outbreak_probability"],
                    "disease_severity": mcda_result["breakdown"]["disease_severity"],
                    "population_impact": mcda_result["breakdown"]["population_impact"],
                    "signal_quality": mcda_result["breakdown"]["signal_quality"],
                    "spatial_cluster_bonus": mcda_result["breakdown"]["spatial_cluster_bonus"]
                },
                "credibility_score": credibility_result["final_credibility"],
                "credibility_breakdown": {
                    "source_authority": credibility_result["breakdown"]["source_authority"],
                    "corroboration": credibility_result["breakdown"]["corroboration"],
                    "completeness": credibility_result["breakdown"]["completeness"],
                    "historical_accuracy": credibility_result["breakdown"]["historical_accuracy"]
                },
                "corroboration_count": credibility_result["corroboration_count"]
            }
            diseases.append(disease_result)
        
        # LAYER 5: Detect Spatial Clusters
        cluster_bonus = 0.0
        if len(all_signals_data) >= 3:
            primary_disease = all_signals_data[0]["disease_name"] if all_signals_data else "default"
            
            cluster_result = self.clustering_engine.detect_clusters(
                signals=all_signals_data,
                disease_name=primary_disease
            )
            
            if cluster_result["clusters_found"]:
                cluster_bonus = cluster_result["cluster_bonus"]
                
                # Update disease results with cluster bonus
                for disease in diseases:
                    if disease["risk_score"] and cluster_bonus > 0:
                        old_risk = disease["risk_score"]
                        new_risk = min(1.0, old_risk * (1.0 + cluster_bonus))
                        disease["risk_score"] = round(new_risk, 4)
                        disease["risk_classification"] = self.scoring_engine.classify_score(new_risk)
                        disease["risk_breakdown"]["spatial_cluster_bonus"] = cluster_bonus
        
        # Step 3: Save to database (if requested and available)
        if save_to_db and self.db_client:
            for idx, signal in enumerate(extraction_result.signals):
                if diseases[idx]["matched"]:
                    disease_result = diseases[idx]
                    disease_match = self.normalization_engine.normalize_disease(
                        signal.disease_name,
                        signal.disease_aliases
                    )
                    
                    try:
                        signal_data = {
                            "article_url": f"api-{datetime.now().timestamp()}",
                            "article_title": title or "API Input",
                            "source_name": "API",
                            "source_credibility": 80,
                            "disease_id": safe_get(disease_match, "id"),
                            "location_name": disease_result["locations"][0]["name"] if disease_result["locations"] else None,
                            "latitude": disease_result["locations"][0]["latitude"] if disease_result["locations"] else None,
                            "longitude": disease_result["locations"][0]["longitude"] if disease_result["locations"] else None,
                            "severity": signal.severity,
                            "case_count": signal.case_count,
                            "death_count": signal.death_count,
                            "raw_extraction": {
                                "disease_name": signal.disease_name,
                                "aliases": signal.disease_aliases,
                                "key_phrases": signal.key_phrases,
                                "time_reference": signal.time_reference
                            },
                            "processed_at": datetime.now().isoformat()
                        }
                        self.db_client.insert_news_signal(signal_data)
                        
                        # Update disease score
                        if disease_result["risk_score"]:
                            self.db_client.update_disease_score(
                                disease_id=safe_get(disease_match, "id"),
                                new_score=disease_result["risk_score"],
                                last_signal_at=datetime.now()
                            )
                        
                        saved_to_db = True
                    except Exception as db_error:
                        print(f"Database save error: {db_error}")
        
        # Calculate processing time
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return {
            "is_health_related": extraction_result.is_health_related,
            "confidence": extraction_result.confidence,
            "diseases": diseases,
            "processing_time_ms": processing_time,
            "saved_to_database": saved_to_db
        }


# Global service instance
detection_service = DetectionService()
