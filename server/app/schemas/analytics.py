from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from uuid import UUID


class DashboardStats(BaseModel):
    total_migrants: int = 0
    active_migrants: int = 0
    quarantined_migrants: int = 0
    total_organisations: int = 0
    total_consultations: int = 0
    active_alerts: int = 0
    active_geofences: int = 0


class DistrictStats(BaseModel):
    district_id: UUID
    district_name: str
    total_migrants: int = 0
    active_migrants: int = 0
    quarantined_migrants: int = 0
    organisation_count: int = 0
    active_alerts: int = 0


class OrganisationStats(BaseModel):
    organisation_id: UUID
    organisation_name: str
    district_name: str
    total_migrants: int = 0
    active_migrants: int = 0
    quarantined_migrants: int = 0


class DiseaseStats(BaseModel):
    disease_name: str
    affected_count: int = 0
    quarantined_count: int = 0


class AlertSummary(BaseModel):
    total_alerts: int = 0
    active_alerts: int = 0
    acknowledged_alerts: int = 0
    resolved_alerts: int = 0
    alerts_by_district: List[Dict[str, Any]] = []

