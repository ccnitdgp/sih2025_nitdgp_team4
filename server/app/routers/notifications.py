"""Notifications router for sending WhatsApp and other notifications."""

from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.deps import CurrentUser, AdminUser, DoctorUser
from app.models.user import UserRole
from app.models.migrant import Migrant
from app.models.organisation import Organisation
from app.services.notification import notification_service
from app.services.auth import get_district_scope

router = APIRouter()


class NotificationRequest(BaseModel):
    """Generic notification request."""
    phone_number: str
    message: str


class MigrantNotificationRequest(BaseModel):
    """Notification request for a specific migrant."""
    migrant_id: UUID
    message: str


class BulkNotificationRequest(BaseModel):
    """Bulk notification request."""
    message: str
    district_id: Optional[UUID] = None
    organisation_id: Optional[UUID] = None


class NotificationResponse(BaseModel):
    """Response for notification attempts."""
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None


@router.post("/send", response_model=NotificationResponse)
def send_notification(
    request: NotificationRequest,
    current_user: AdminUser,
):
    """
    Send a WhatsApp notification to any phone number.
    Admin/SuperAdmin only.
    """
    from app.services.notification import notification_service
    
    success, message_id, error = notification_service._send_whatsapp_message(
        request.phone_number,
        request.message
    )
    
    if success:
        return NotificationResponse(success=True, message_id=message_id)
    else:
        return NotificationResponse(success=False, error=error)


@router.post("/migrant/{migrant_id}/registration")
def notify_migrant_registration(
    migrant_id: UUID,
    current_user: DoctorUser,
    db: Session = Depends(get_db),
):
    """
    Send registration confirmation to a migrant.
    Called after creating UMID.
    """
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(status_code=404, detail="Migrant not found")
    
    # Check access
    scope = get_district_scope(current_user)
    if scope and migrant.district_id != scope:
        raise HTTPException(status_code=403, detail="Access denied")
    
    success, result = notification_service.notify_migrant_registration(
        migrant=migrant,
        umid=migrant.umid
    )
    
    return {
        "success": success,
        "message": "Registration notification sent" if success else result,
        "migrant_phone": migrant.phone,
        "umid": migrant.umid
    }


@router.post("/migrant/{migrant_id}/quarantine")
def notify_migrant_quarantine(
    migrant_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Send quarantine notification to a migrant.
    Called after creating geofence.
    """
    from app.models.geofence import Geofence
    
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(status_code=404, detail="Migrant not found")
    
    # Get active geofence
    geofence = db.query(Geofence).filter(
        Geofence.migrant_id == migrant_id,
        Geofence.is_active == True
    ).first()
    
    if not geofence:
        raise HTTPException(status_code=404, detail="No active geofence for migrant")
    
    disease = geofence.disease_name or (
        migrant.current_diseases[0] if migrant.current_diseases else "Unknown"
    )
    
    success, result = notification_service.notify_migrant_quarantine(
        migrant=migrant,
        disease=disease,
        geofence_radius=geofence.radius_meters,
        valid_until=geofence.valid_until
    )
    
    return {
        "success": success,
        "message": "Quarantine notification sent" if success else result,
        "migrant_phone": migrant.phone
    }


@router.post("/migrant/{migrant_id}/geofence-breach")
def notify_geofence_breach(
    migrant_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Send geofence breach warning to migrant and alert to admins.
    """
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(status_code=404, detail="Migrant not found")
    
    # Notify migrant
    migrant_success, migrant_result = notification_service.notify_migrant_geofence_breach(migrant)
    
    # Notify admins
    admin_results = notification_service.notify_admin_geofence_breach(
        db=db,
        district_id=migrant.district_id,
        migrant=migrant,
        distance_from_fence=100.0  # Default, should be passed from alert
    )
    
    return {
        "migrant_notified": migrant_success,
        "admins_notified": len([r for r in admin_results if r[1]]),
        "total_admins": len(admin_results)
    }


@router.post("/disease-alert")
def send_disease_alert(
    migrant_id: UUID,
    disease: str,
    severity: str = "medium",
    current_user: DoctorUser = None,
    db: Session = Depends(get_db),
):
    """
    Send disease alert to admins when a contagious disease is detected.
    Triggered by inference engine.
    """
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    if not migrant:
        raise HTTPException(status_code=404, detail="Migrant not found")
    
    admin_results = notification_service.notify_admin_disease_alert(
        db=db,
        district_id=migrant.district_id,
        migrant=migrant,
        disease=disease,
        severity=severity
    )
    
    return {
        "success": True,
        "admins_notified": len([r for r in admin_results if r[1]]),
        "total_admins": len(admin_results),
        "disease": disease,
        "patient_umid": migrant.umid
    }


@router.post("/compliance-violation/{organisation_id}")
def send_compliance_violation_alert(
    organisation_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Send compliance violation notifications to organisation and admins.
    """
    from app.models.compliance import ComplianceViolation, ViolationStatus, ViolationSeverity
    
    org = db.query(Organisation).filter(Organisation.id == organisation_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organisation not found")
    
    # Get active violations
    violations = db.query(ComplianceViolation).filter(
        ComplianceViolation.organisation_id == organisation_id,
        ComplianceViolation.status == ViolationStatus.ACTIVE
    ).all()
    
    if not violations:
        return {"success": True, "message": "No active violations"}
    
    # Build violation summary
    critical_count = sum(1 for v in violations if v.severity == ViolationSeverity.CRITICAL)
    high_count = sum(1 for v in violations if v.severity == ViolationSeverity.HIGH)
    
    summary = f"Critical: {critical_count}, High: {high_count}\n\n"
    for v in violations[:3]:  # Top 3 violations
        summary += f"• {v.rule_code}: {v.rule_title}\n"
    
    if len(violations) > 3:
        summary += f"\n...and {len(violations) - 3} more violations"
    
    # Notify organisation
    org_success, org_result = notification_service.notify_organisation_compliance_violation(
        org=org,
        violation_summary=summary,
        total_violations=len(violations)
    )
    
    # Notify admins
    admin_results = notification_service.notify_admin_compliance_violation(
        db=db,
        district_id=org.district_id,
        org=org,
        total_violations=len(violations),
        critical_count=critical_count
    )
    
    return {
        "organisation_notified": org_success,
        "admins_notified": len([r for r in admin_results if r[1]]),
        "total_violations": len(violations),
        "critical_violations": critical_count
    }


@router.get("/status")
def get_notification_status(current_user: AdminUser):
    """
    Check notification service status.
    """
    from app.services.notification import whatsapp_config
    
    return {
        "whatsapp_configured": whatsapp_config.is_configured,
        "whatsapp_phone_id": whatsapp_config.phone_number_id[:10] + "..." if whatsapp_config.phone_number_id else None,
    }

