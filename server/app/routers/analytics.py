"""Analytics router for Admin/SuperAdmin dashboards."""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.deps import AdminUser
from app.models.user import UserRole
from app.models.migrant import Migrant, MigrantStatus
from app.models.organisation import Organisation
from app.models.consultation import Consultation
from app.models.alert import Alert, AlertStatus
from app.models.geofence import Geofence
from app.models.district import District
from app.schemas.analytics import (
    DashboardStats, DistrictStats, OrganisationStats, DiseaseStats, AlertSummary
)
from app.services.auth import get_district_scope

router = APIRouter()


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    district_id: Optional[UUID] = Query(None),
):
    """Get overall dashboard statistics. Scoped by district for Admin."""
    # Determine scope
    scope = get_district_scope(current_user)
    if scope:
        district_filter = scope
    elif district_id:
        district_filter = district_id
    else:
        district_filter = None
    
    # Build base queries
    migrant_query = db.query(Migrant)
    org_query = db.query(Organisation)
    consultation_query = db.query(Consultation)
    alert_query = db.query(Alert)
    geofence_query = db.query(Geofence)
    
    if district_filter:
        migrant_query = migrant_query.filter(Migrant.district_id == district_filter)
        org_query = org_query.filter(Organisation.district_id == district_filter)
        # For consultations, join with migrant
        consultation_query = consultation_query.join(Migrant).filter(
            Migrant.district_id == district_filter
        )
        alert_query = alert_query.join(Migrant).filter(
            Migrant.district_id == district_filter
        )
        geofence_query = geofence_query.join(Migrant).filter(
            Migrant.district_id == district_filter
        )
    
    return DashboardStats(
        total_migrants=migrant_query.count(),
        active_migrants=migrant_query.filter(Migrant.status == MigrantStatus.ACTIVE).count(),
        quarantined_migrants=migrant_query.filter(Migrant.is_quarantined == True).count(),
        total_organisations=org_query.count(),
        total_consultations=consultation_query.count(),
        active_alerts=alert_query.filter(
            Alert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED])
        ).count(),
        active_geofences=geofence_query.filter(Geofence.is_active == True).count(),
    )


@router.get("/districts", response_model=List[DistrictStats])
def get_district_stats(
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Get statistics per district.
    Only available to SuperAdmin (Admin sees only their district in dashboard).
    """
    scope = get_district_scope(current_user)
    
    districts_query = db.query(District)
    if scope:
        districts_query = districts_query.filter(District.id == scope)
    
    districts = districts_query.all()
    
    result = []
    for district in districts:
        total_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.district_id == district.id
        ).scalar()
        
        active_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.district_id == district.id,
            Migrant.status == MigrantStatus.ACTIVE
        ).scalar()
        
        quarantined_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.district_id == district.id,
            Migrant.is_quarantined == True
        ).scalar()
        
        org_count = db.query(func.count(Organisation.id)).filter(
            Organisation.district_id == district.id
        ).scalar()
        
        active_alerts = db.query(func.count(Alert.id)).join(Migrant).filter(
            Migrant.district_id == district.id,
            Alert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED])
        ).scalar()
        
        result.append(DistrictStats(
            district_id=district.id,
            district_name=district.name,
            total_migrants=total_migrants,
            active_migrants=active_migrants,
            quarantined_migrants=quarantined_migrants,
            organisation_count=org_count,
            active_alerts=active_alerts,
        ))
    
    return result


@router.get("/organisations", response_model=List[OrganisationStats])
def get_organisation_stats(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    district_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """Get statistics per organisation."""
    scope = get_district_scope(current_user)
    
    org_query = db.query(Organisation).join(District)
    if scope:
        org_query = org_query.filter(Organisation.district_id == scope)
    elif district_id:
        org_query = org_query.filter(Organisation.district_id == district_id)
    
    organisations = org_query.offset(skip).limit(limit).all()
    
    result = []
    for org in organisations:
        district = db.query(District).filter(District.id == org.district_id).first()
        
        total_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.organisation_id == org.id
        ).scalar()
        
        active_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.organisation_id == org.id,
            Migrant.status == MigrantStatus.ACTIVE
        ).scalar()
        
        quarantined_migrants = db.query(func.count(Migrant.id)).filter(
            Migrant.organisation_id == org.id,
            Migrant.is_quarantined == True
        ).scalar()
        
        result.append(OrganisationStats(
            organisation_id=org.id,
            organisation_name=org.name,
            district_name=district.name if district else "Unknown",
            total_migrants=total_migrants,
            active_migrants=active_migrants,
            quarantined_migrants=quarantined_migrants,
        ))
    
    return result


@router.get("/diseases", response_model=List[DiseaseStats])
def get_disease_stats(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    district_id: Optional[UUID] = Query(None),
):
    """Get statistics per disease (from current_diseases field)."""
    scope = get_district_scope(current_user)
    
    migrant_query = db.query(Migrant)
    if scope:
        migrant_query = migrant_query.filter(Migrant.district_id == scope)
    elif district_id:
        migrant_query = migrant_query.filter(Migrant.district_id == district_id)
    
    migrants = migrant_query.filter(Migrant.current_diseases != None).all()
    
    # Aggregate diseases
    disease_counts = {}
    disease_quarantined = {}
    
    for migrant in migrants:
        if migrant.current_diseases:
            for disease in migrant.current_diseases:
                disease_counts[disease] = disease_counts.get(disease, 0) + 1
                if migrant.is_quarantined:
                    disease_quarantined[disease] = disease_quarantined.get(disease, 0) + 1
    
    result = []
    for disease, count in sorted(disease_counts.items(), key=lambda x: -x[1]):
        result.append(DiseaseStats(
            disease_name=disease,
            affected_count=count,
            quarantined_count=disease_quarantined.get(disease, 0),
        ))
    
    return result


@router.get("/alerts/summary", response_model=AlertSummary)
def get_alert_summary(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    district_id: Optional[UUID] = Query(None),
):
    """Get alert summary statistics."""
    scope = get_district_scope(current_user)
    
    alert_query = db.query(Alert).join(Migrant)
    if scope:
        alert_query = alert_query.filter(Migrant.district_id == scope)
    elif district_id:
        alert_query = alert_query.filter(Migrant.district_id == district_id)
    
    total_alerts = alert_query.count()
    active_alerts = alert_query.filter(Alert.status == AlertStatus.ACTIVE).count()
    acknowledged_alerts = alert_query.filter(Alert.status == AlertStatus.ACKNOWLEDGED).count()
    resolved_alerts = alert_query.filter(Alert.status == AlertStatus.RESOLVED).count()
    
    # Alerts by district (for SuperAdmin)
    alerts_by_district = []
    if not scope:
        districts = db.query(District).all()
        for district in districts:
            district_alert_count = db.query(func.count(Alert.id)).join(Migrant).filter(
                Migrant.district_id == district.id,
                Alert.status.in_([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED])
            ).scalar()
            alerts_by_district.append({
                "district_id": str(district.id),
                "district_name": district.name,
                "active_alerts": district_alert_count,
            })
    
    return AlertSummary(
        total_alerts=total_alerts,
        active_alerts=active_alerts,
        acknowledged_alerts=acknowledged_alerts,
        resolved_alerts=resolved_alerts,
        alerts_by_district=alerts_by_district,
    )

