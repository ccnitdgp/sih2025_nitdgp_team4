"""Inference router for disease detection and analysis."""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.deps import CurrentUser, DoctorUser
from app.models.migrant import Migrant
from app.services.inference import inference_engine
from app.services.notification import notification_service

router = APIRouter()


class SymptomAnalysisRequest(BaseModel):
    """Request for symptom analysis."""
    symptoms: str
    location: Optional[str] = None
    migrant_id: Optional[UUID] = None


class OutbreakAssessmentRequest(BaseModel):
    """Request for outbreak risk assessment."""
    disease: str
    location: str
    case_count: int
    time_period_days: int = 7


@router.post("/analyze-symptoms")
def analyze_symptoms(
    request: SymptomAnalysisRequest,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """
    Analyze symptoms text to detect potential diseases.
    Returns detected diseases with risk scores.
    
    This is called during consultation to assist diagnosis.
    """
    # Initialize engine if needed
    if not inference_engine.initialized:
        inference_engine.initialize()
    
    # Run analysis
    result = inference_engine.analyze_symptoms(
        symptoms=request.symptoms,
        location=request.location
    )
    
    # If migrant specified and high-risk disease detected, trigger alerts
    if request.migrant_id and result.get("diseases"):
        migrant = db.query(Migrant).filter(Migrant.id == request.migrant_id).first()
        
        if migrant:
            high_risk_diseases = [
                d for d in result["diseases"]
                if d.get("risk_level") in ["HIGH", "CRITICAL"]
            ]
            
            for disease in high_risk_diseases:
                # Notify admins about high-risk disease
                notification_service.notify_admin_disease_alert(
                    db=db,
                    district_id=migrant.district_id,
                    migrant=migrant,
                    disease=disease["disease_name"],
                    severity=disease.get("risk_level", "HIGH")
                )
            
            # Add migrant context to result
            result["migrant"] = {
                "id": str(migrant.id),
                "umid": migrant.umid,
                "name": migrant.name,
                "alerts_triggered": len(high_risk_diseases)
            }
    
    return result


@router.post("/assess-outbreak")
def assess_outbreak_risk(
    request: OutbreakAssessmentRequest,
    current_user: DoctorUser,
):
    """
    Assess outbreak risk for a disease in a specific location.
    """
    if not inference_engine.initialized:
        inference_engine.initialize()
    
    result = inference_engine.assess_outbreak_risk(
        disease=request.disease,
        location=request.location,
        case_count=request.case_count,
        time_period_days=request.time_period_days
    )
    
    return result


@router.post("/consultation/{consultation_id}/analyze")
def analyze_consultation(
    consultation_id: UUID,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """
    Analyze an existing consultation's symptoms.
    Updates the consultation with inference results.
    """
    from app.models.consultation import Consultation
    
    consultation = db.query(Consultation).filter(
        Consultation.id == consultation_id
    ).first()
    
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found")
    
    # Check if doctor owns this consultation
    if current_user.role.value == "doctor" and consultation.doctor_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not consultation.symptoms:
        return {"message": "No symptoms recorded in consultation"}
    
    # Get migrant for location context
    migrant = db.query(Migrant).filter(Migrant.id == consultation.migrant_id).first()
    
    # Initialize and run analysis
    if not inference_engine.initialized:
        inference_engine.initialize()
    
    result = inference_engine.analyze_symptoms(
        symptoms=consultation.symptoms,
        location=migrant.district.name if migrant and migrant.district else None
    )
    
    # If diseases detected and high risk, update migrant and notify
    if result.get("diseases"):
        high_risk = [d for d in result["diseases"] if d.get("risk_level") in ["HIGH", "CRITICAL"]]
        
        if high_risk and migrant:
            # Update migrant's current diseases
            disease_names = [d["disease_name"] for d in high_risk]
            if migrant.current_diseases:
                migrant.current_diseases = list(set(migrant.current_diseases + disease_names))
            else:
                migrant.current_diseases = disease_names
            
            db.commit()
            
            # Trigger notifications
            for disease in high_risk:
                notification_service.notify_admin_disease_alert(
                    db=db,
                    district_id=migrant.district_id,
                    migrant=migrant,
                    disease=disease["disease_name"],
                    severity=disease.get("risk_level", "HIGH")
                )
            
            result["migrant_updated"] = True
            result["diseases_added"] = disease_names
            result["alerts_sent"] = len(high_risk)
    
    return result


@router.get("/health")
def inference_health_check(current_user: CurrentUser):
    """
    Check health status of inference engine.
    """
    return {
        "status": "healthy" if inference_engine.initialized else "not_initialized",
        **inference_engine.get_health_status()
    }


@router.post("/initialize")
def initialize_inference(current_user: DoctorUser):
    """
    Initialize the inference engine.
    """
    success = inference_engine.initialize()
    
    return {
        "initialized": success,
        **inference_engine.get_health_status()
    }

