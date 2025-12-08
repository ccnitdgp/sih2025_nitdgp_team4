"""
FastAPI Application for Disease Detection System
"""
import os
import sys
from typing import Dict, List, Optional
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from engines.extraction import ExtractionEngine
from engines.normalization import NormalizationEngine
from engines.scoring import ScoringEngine
from engines.credibility import CredibilityEngine
from engines.bayesian import BayesianEngine
from engines.clustering import ClusteringEngine
from engines.validation import ValidationEngine
from models.database import get_db_client

import uvicorn
import math


# ============================================================================
# Request/Response Models
# ============================================================================

class ArticleRequest(BaseModel):
    """Request model for article processing"""
    text: str = Field(..., min_length=10, description="Article text to analyze")
    title: str = Field(default="", description="Optional article title")
    save_to_db: bool = Field(default=False, description="Save results to database")


class LocationResult(BaseModel):
    """Location with coordinates"""
    name: str
    country: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]


class RiskBreakdown(BaseModel):
    """Risk score breakdown"""
    outbreak_probability: float
    disease_severity: float
    population_impact: float
    signal_quality: float
    spatial_cluster_bonus: float


class CredibilityBreakdown(BaseModel):
    """Credibility score breakdown"""
    source_authority: float
    corroboration: float
    completeness: float
    historical_accuracy: float


class DiseaseResult(BaseModel):
    """Disease detection result with advanced scoring"""
    disease_name: str
    icd_code: Optional[str]
    icd_title: Optional[str]
    matched: bool
    severity: str
    status: str
    case_count: Optional[int]
    death_count: Optional[int]
    locations: List[LocationResult]
    key_phrases: List[str]
    # Advanced scoring fields
    risk_score: Optional[float] = None
    risk_classification: Optional[str] = None
    score_change: Optional[str] = None
    risk_breakdown: Optional[RiskBreakdown] = None
    credibility_score: Optional[float] = None
    credibility_breakdown: Optional[CredibilityBreakdown] = None
    corroboration_count: int = 1


class ProcessResponse(BaseModel):
    """Response model for article processing"""
    is_health_related: bool
    confidence: float
    diseases: List[DiseaseResult]
    processing_time_ms: int
    saved_to_database: bool = False


# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="Arogyam Disease Detection API",
    description="Extract and normalize disease information from article text",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engines
validation_engine = None
extraction_engine = None
normalization_engine = None
scoring_engine = None
credibility_engine = None
bayesian_engine = None
clustering_engine = None
db_client = None


@app.on_event("startup")
async def startup_event():
    """Initialize engines on startup"""
    global validation_engine, extraction_engine, normalization_engine, scoring_engine, credibility_engine, bayesian_engine, clustering_engine, db_client
    
    print("Initializing 5-layer risk assessment system...")
    
    # Initialize validation engine (guardrails)
    validation_engine = ValidationEngine()
    print("✓ Validation engine loaded (guardrails)")
    
    # Initialize extraction engine
    extraction_engine = ExtractionEngine()
    print("✓ Extraction engine loaded")
    
    # Initialize normalization engine
    normalization_engine = NormalizationEngine()
    
    # Load diseases from CSV
    csv_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "data",
        "icd11_diseases.csv"
    )
    
    if os.path.exists(csv_path):
        normalization_engine.load_diseases_from_csv(csv_path)
        print(f"✓ Normalization engine loaded with disease database")
    else:
        print("⚠ Disease CSV not found, normalization will be limited")
    
    # Initialize Layer 1: Credibility scoring
    credibility_engine = CredibilityEngine()
    print("✓ Layer 1: Credibility engine loaded")
    
    # Initialize Layer 2: Bayesian risk assessment
    bayesian_engine = BayesianEngine()
    print("✓ Layer 2: Bayesian engine loaded")
    
    # Initialize Layer 3: MCDA/AHP scoring
    scoring_engine = ScoringEngine()
    print("✓ Layer 3: MCDA/AHP scoring engine loaded")
    
    # Initialize Layer 5: Spatial clustering
    clustering_engine = ClusteringEngine()
    print("✓ Layer 5: Spatial clustering engine loaded")
    
    # Try to initialize database (optional)
    try:
        db_client = get_db_client()
        print("✓ Database connected")
    except Exception as e:
        print(f"⚠ Database not available: {e}")
        db_client = None
    
    print("=" * 60)
    print("✓ All engines initialized successfully!")
    print("=" * 60)


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the frontend HTML"""
    html_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "static",
        "index.html"
    )
    
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    
    return """
    <html>
        <body>
            <h1>Arogyam Disease Detection API</h1>
            <p>Frontend not found. Access API docs at <a href="/docs">/docs</a></p>
        </body>
    </html>
    """


@app.post("/api/process", response_model=ProcessResponse)
async def process_article(request: ArticleRequest):
    """
    Process article text through FULL pipeline:
    0. Validation (guardrails) - check if input is legitimate
    1. Extraction (disease signals)
    2. Normalization (ICD-11 + geocoding)
    3. Scoring (risk calculation)
    4. Optional: Database save
    
    Returns complete results with risk scores and classifications.
    """
    start_time = datetime.now()
    saved_to_db = False
    
    try:
        # Step 0: VALIDATION (Guardrails)
        validation_result = validation_engine.validate_input(request.text, request.title)
        
        if not validation_result["is_valid"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid input: {validation_result['reason']}"
            )
        
        # Step 1: Extract signals
        extraction_result = extraction_engine.extract_from_text(
            title=request.title or "User Input",
            content=request.text,
            source="Web UI"
        )
        
        # Helper to convert NaN to None
        def safe_get(d, key):
            if not d:
                return None
            val = d.get(key)
            if val is None or (isinstance(val, float) and math.isnan(val)):
                return None
            return val
        
        # Step 2: Process each signal through ALL 5 LAYERS
        diseases = []
        all_signals_data = []  # Collect for clustering
        
        for signal in extraction_result.signals:
            # Normalize disease
            disease_match = normalization_engine.normalize_disease(
                signal.disease_name,
                signal.disease_aliases
            )
            
            # Normalize locations
            locations = []
            for loc in signal.locations:
                loc_result = normalization_engine.normalize_location(loc)
                locations.append(LocationResult(
                    name=loc_result["name"],
                    country=loc_result["country"],
                    latitude=loc_result["latitude"],
                    longitude=loc_result["longitude"]
                ))
            
            # Get location name and coordinates for clustering
            location_name = locations[0].name if locations else ""
            lat = locations[0].latitude if locations else None
            lon = locations[0].longitude if locations else None
            
            # LAYER 1: Calculate Credibility Score
            signal_data_for_credibility = {
                "location_name": location_name,
                "case_count": signal.case_count,
                "death_count": signal.death_count,
                "time_reference": signal.time_reference,
                "locations": locations
            }
            
            credibility_result = credibility_engine.calculate_credibility(
                source_name="Web UI",
                source_credibility=80,
                signal_data=signal_data_for_credibility,
                corroboration_count=1  # TODO: Query database for corroboration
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
            
            bayesian_result = bayesian_engine.calculate_outbreak_probability(
                disease_metadata=disease_metadata,
                signal_data=signal_data_for_bayesian,
                location=location_name,
                current_date=datetime.now()
            )
            
            # LAYER 3: Calculate Disease Severity Score
            disease_severity = scoring_engine.calculate_disease_severity_score(disease_metadata)
            
            # Calculate Population Impact Score
            population_impact = scoring_engine.calculate_population_impact_score(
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
            mcda_result = scoring_engine.calculate_final_risk_score(
                outbreak_probability=bayesian_result["outbreak_probability"],
                disease_severity=disease_severity,
                population_impact=population_impact,
                signal_quality=credibility_result["final_credibility"],
                spatial_cluster_bonus=0.0  # Will update after clustering
            )
            
            risk_score = mcda_result["final_score"]
            risk_classification = scoring_engine.classify_score(risk_score)
            
            # Score change tracking
            current_score = disease_match.get('risk_score', 0.0) if disease_match else 0.0
            if current_score > 0:
                score_change = f"{current_score:.4f} → {risk_score:.4f}"
            else:
                score_change = f"0.0000 → {risk_score:.4f}"
            
            # Build result with full breakdown
            disease_result = DiseaseResult(
                disease_name=signal.disease_name,
                icd_code=safe_get(disease_match, "icd_code"),
                icd_title=safe_get(disease_match, "title"),
                matched=disease_match is not None,
                severity=signal.severity,
                status=signal.status,
                case_count=signal.case_count,
                death_count=signal.death_count,
                locations=locations,
                key_phrases=signal.key_phrases,
                risk_score=risk_score,
                risk_classification=risk_classification,
                score_change=score_change,
                risk_breakdown=RiskBreakdown(
                    outbreak_probability=mcda_result["breakdown"]["outbreak_probability"],
                    disease_severity=mcda_result["breakdown"]["disease_severity"],
                    population_impact=mcda_result["breakdown"]["population_impact"],
                    signal_quality=mcda_result["breakdown"]["signal_quality"],
                    spatial_cluster_bonus=mcda_result["breakdown"]["spatial_cluster_bonus"]
                ),
                credibility_score=credibility_result["final_credibility"],
                credibility_breakdown=CredibilityBreakdown(
                    source_authority=credibility_result["breakdown"]["source_authority"],
                    corroboration=credibility_result["breakdown"]["corroboration"],
                    completeness=credibility_result["breakdown"]["completeness"],
                    historical_accuracy=credibility_result["breakdown"]["historical_accuracy"]
                ),
                corroboration_count=credibility_result["corroboration_count"]
            )
            diseases.append(disease_result)
        
        # LAYER 5: Detect Spatial Clusters (if multiple signals with coordinates)
        cluster_bonus = 0.0
        if len(all_signals_data) >= 3:
            # Get disease name for clustering parameters
            primary_disease = all_signals_data[0]["disease_name"] if all_signals_data else "default"
            
            cluster_result = clustering_engine.detect_clusters(
                signals=all_signals_data,
                disease_name=primary_disease
            )
            
            if cluster_result["clusters_found"]:
                cluster_bonus = cluster_result["cluster_bonus"]
                
                # Update disease results with cluster bonus
                for disease in diseases:
                    if disease.risk_score and cluster_bonus > 0:
                        # Recalculate with cluster bonus
                        old_risk = disease.risk_score
                        new_risk = min(1.0, old_risk * (1.0 + cluster_bonus))
                        disease.risk_score = round(new_risk, 4)
                        disease.risk_classification = scoring_engine.classify_score(new_risk)
                        # Update breakdown
                        if disease.risk_breakdown:
                            disease.risk_breakdown.spatial_cluster_bonus = cluster_bonus
        
        # Step 3: Save to database (if requested and available)
        for idx, signal in enumerate(extraction_result.signals):
            if request.save_to_db and db_client and diseases[idx].matched:
                disease_result = diseases[idx]
                disease_match = normalization_engine.normalize_disease(
                    signal.disease_name,
                    signal.disease_aliases
                )
                
                try:
                    # Save news signal
                    signal_data = {
                        "article_url": f"web-ui-{datetime.now().timestamp()}",
                        "article_title": request.title or "Web UI Input",
                        "source_name": "Web UI",
                        "source_credibility": 80,
                        "disease_id": safe_get(disease_match, "id"),
                        "location_name": disease_result.locations[0].name if disease_result.locations else None,
                        "latitude": disease_result.locations[0].latitude if disease_result.locations else None,
                        "longitude": disease_result.locations[0].longitude if disease_result.locations else None,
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
                    db_client.insert_news_signal(signal_data)
                    
                    # Update disease score
                    if disease_result.risk_score:
                        db_client.update_disease_score(
                            disease_id=safe_get(disease_match, "id"),
                            new_score=disease_result.risk_score,
                            last_signal_at=datetime.now()
                        )
                    
                    saved_to_db = True
                except Exception as db_error:
                    print(f"Database save error: {db_error}")
        
        # Calculate processing time
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
        
        return ProcessResponse(
            is_health_related=extraction_result.is_health_related,
            confidence=extraction_result.confidence,
            diseases=diseases,
            processing_time_ms=processing_time,
            saved_to_database=saved_to_db
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "engines": {
            "validation": validation_engine is not None,
            "validation_guardrails": validation_engine is not None,
            "extraction": extraction_engine is not None,
            "normalization": normalization_engine is not None,
            "layer_1_credibility": credibility_engine is not None,
            "layer_2_bayesian": bayesian_engine is not None,
            "layer_3_mcda": scoring_engine is not None,
            "layer_5_clustering": clustering_engine is not None,
            "database": db_client is not None
        }
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
