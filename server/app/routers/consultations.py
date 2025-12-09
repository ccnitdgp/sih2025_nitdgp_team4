"""Consultations router for doctor-migrant appointments."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser, DoctorUser
from app.models.user import UserRole
from app.models.consultation import Consultation
from app.models.migrant import Migrant
from app.schemas.consultation import (
    ConsultationCreate, ConsultationUpdate, ConsultationResponse, ConsultationWithDetails
)
from app.services.auth import get_district_scope

router = APIRouter()


@router.post("", response_model=ConsultationResponse)
def create_consultation(
    consultation_data: ConsultationCreate,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """
    Create a new consultation. Only doctors can create consultations.
    SuperAdmin and Admin can also create on behalf of system.
    """
    # Verify migrant exists
    migrant = db.query(Migrant).filter(Migrant.id == consultation_data.migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Check access based on district
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this migrant",
        )
    
    consultation = Consultation(
        migrant_id=consultation_data.migrant_id,
        doctor_id=current_user.id,
        consultation_type=consultation_data.consultation_type,
        scheduled_at=consultation_data.scheduled_at,
        symptoms=consultation_data.symptoms,
        diagnosis=consultation_data.diagnosis,
        prescription=[p.model_dump() for p in consultation_data.prescription] if consultation_data.prescription else [],
        notes=consultation_data.notes,
        follow_up_date=consultation_data.follow_up_date,
    )
    
    db.add(consultation)
    db.commit()
    db.refresh(consultation)
    
    return consultation


@router.get("", response_model=List[ConsultationResponse])
def list_consultations(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    migrant_id: Optional[UUID] = Query(None),
    doctor_id: Optional[UUID] = Query(None),
    consultation_type: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List consultations with optional filters."""
    query = db.query(Consultation)
    
    # If doctor, only show their consultations
    if current_user.role == UserRole.DOCTOR:
        query = query.filter(Consultation.doctor_id == current_user.id)
    
    if migrant_id:
        query = query.filter(Consultation.migrant_id == migrant_id)
    
    if doctor_id and current_user.role != UserRole.DOCTOR:
        query = query.filter(Consultation.doctor_id == doctor_id)
    
    if consultation_type:
        query = query.filter(Consultation.consultation_type == consultation_type)
    
    return query.order_by(Consultation.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{consultation_id}", response_model=ConsultationResponse)
def get_consultation(
    consultation_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
):
    """Get consultation by ID."""
    consultation = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consultation not found",
        )
    
    # Check access
    if current_user.role == UserRole.DOCTOR:
        if consultation.doctor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    return consultation


@router.patch("/{consultation_id}", response_model=ConsultationResponse)
def update_consultation(
    consultation_id: UUID,
    consultation_data: ConsultationUpdate,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """Update consultation. Only the doctor who created it can update."""
    consultation = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consultation not found",
        )
    
    # Check if doctor owns this consultation
    if current_user.role == UserRole.DOCTOR:
        if consultation.doctor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    update_data = consultation_data.model_dump(exclude_unset=True)
    
    # Handle prescription separately if present
    if "prescription" in update_data and update_data["prescription"]:
        update_data["prescription"] = [p.model_dump() if hasattr(p, 'model_dump') else p for p in update_data["prescription"]]
    
    for field, value in update_data.items():
        setattr(consultation, field, value)
    
    db.commit()
    db.refresh(consultation)
    
    return consultation


@router.post("/{consultation_id}/complete", response_model=ConsultationResponse)
def complete_consultation(
    consultation_id: UUID,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """Mark consultation as completed by setting conducted_at."""
    consultation = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consultation not found",
        )
    
    if current_user.role == UserRole.DOCTOR:
        if consultation.doctor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    consultation.conducted_at = datetime.utcnow()
    db.commit()
    db.refresh(consultation)
    
    return consultation


@router.get("/migrant/{migrant_id}/history", response_model=List[ConsultationResponse])
def get_migrant_consultation_history(
    migrant_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """Get all consultations for a migrant (medical history)."""
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    consultations = db.query(Consultation).filter(
        Consultation.migrant_id == migrant_id
    ).order_by(Consultation.created_at.desc()).offset(skip).limit(limit).all()
    
    return consultations


@router.post("/{consultation_id}/analyze")
def analyze_consultation_symptoms(
    consultation_id: UUID,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """
    Analyze consultation symptoms using inference engine.
    Returns detected diseases with risk levels.
    Can trigger alerts for high-risk diseases.
    """
    from app.services.inference import inference_engine
    from app.services.notification import notification_service
    
    consultation = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consultation not found",
        )
    
    # Check access
    if current_user.role == UserRole.DOCTOR:
        if consultation.doctor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    if not consultation.symptoms:
        return {"message": "No symptoms recorded", "diseases": []}
    
    # Get migrant for context
    migrant = db.query(Migrant).filter(Migrant.id == consultation.migrant_id).first()
    
    # Initialize and run analysis
    if not inference_engine.initialized:
        inference_engine.initialize()
    
    result = inference_engine.analyze_symptoms(
        symptoms=consultation.symptoms,
        location=migrant.district.name if migrant and migrant.district else None
    )
    
    # Handle high-risk diseases
    if result.get("diseases"):
        high_risk = [d for d in result["diseases"] if d.get("risk_level") in ["HIGH", "CRITICAL"]]
        
        if high_risk and migrant:
            # Update migrant's current diseases
            disease_names = [d["disease_name"] for d in high_risk]
            if migrant.current_diseases:
                migrant.current_diseases = list(set(migrant.current_diseases + disease_names))
            else:
                migrant.current_diseases = disease_names
            
            # Update migrant quarantine status if CRITICAL
            critical = [d for d in high_risk if d.get("risk_level") == "CRITICAL"]
            if critical:
                migrant.is_quarantined = True
            
            db.commit()
            
            # Notify admins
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
            result["quarantine_triggered"] = bool(critical)
            result["alerts_sent"] = len(high_risk)
    
    return result


@router.post("/{consultation_id}/notify")
def send_consultation_notification(
    consultation_id: UUID,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """
    Send consultation summary to migrant via WhatsApp.
    """
    from app.services.notification import notification_service
    
    consultation = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consultation not found",
        )
    
    # Check access
    if current_user.role == UserRole.DOCTOR:
        if consultation.doctor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied",
            )
    
    migrant = db.query(Migrant).filter(Migrant.id == consultation.migrant_id).first()
    if not migrant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Migrant not found",
        )
    
    success, result = notification_service.notify_migrant_consultation(
        migrant=migrant,
        diagnosis=consultation.diagnosis or "Under assessment",
        doctor_name=current_user.full_name,
        follow_up_date=consultation.follow_up_date
    )
    
    return {
        "success": success,
        "message": "Notification sent" if success else result,
        "migrant_phone": migrant.phone
    }

