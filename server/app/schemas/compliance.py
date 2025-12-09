"""Schemas for compliance and violation tracking."""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from app.models.compliance import ViolationSeverity, ViolationStatus, ComplianceCategory


class OrganisationComplianceBase(BaseModel):
    declared_worker_count: int = 0
    registration_number: Optional[str] = None
    registration_date: Optional[datetime] = None
    registration_valid_until: Optional[datetime] = None
    registration_fee_paid: float = 0.0
    license_number: Optional[str] = None
    license_valid_until: Optional[datetime] = None
    security_deposit_amount: float = 0.0
    has_medical_facilities: bool = False
    has_canteen: Optional[bool] = None
    has_rest_rooms: bool = False
    has_creche: Optional[bool] = None
    has_residential_accommodation: bool = False
    passbooks_issued: int = 0
    annual_return_submitted: bool = False
    annual_return_date: Optional[datetime] = None


class OrganisationComplianceCreate(OrganisationComplianceBase):
    organisation_id: UUID


class OrganisationComplianceUpdate(BaseModel):
    declared_worker_count: Optional[int] = None
    registration_number: Optional[str] = None
    registration_date: Optional[datetime] = None
    registration_valid_until: Optional[datetime] = None
    registration_fee_paid: Optional[float] = None
    license_number: Optional[str] = None
    license_valid_until: Optional[datetime] = None
    security_deposit_amount: Optional[float] = None
    has_medical_facilities: Optional[bool] = None
    has_canteen: Optional[bool] = None
    has_rest_rooms: Optional[bool] = None
    has_creche: Optional[bool] = None
    has_residential_accommodation: Optional[bool] = None
    passbooks_issued: Optional[int] = None
    annual_return_submitted: Optional[bool] = None
    annual_return_date: Optional[datetime] = None


class OrganisationComplianceResponse(OrganisationComplianceBase):
    id: UUID
    organisation_id: UUID
    registered_worker_count: int
    compliance_score: float
    last_audit_date: Optional[datetime]
    next_audit_due: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ComplianceViolationBase(BaseModel):
    rule_code: str
    rule_title: str
    category: ComplianceCategory
    severity: ViolationSeverity = ViolationSeverity.MEDIUM
    description: str
    legal_reference: Optional[str] = None
    recommended_action: Optional[str] = None
    potential_penalty: Optional[str] = None
    compliance_deadline: Optional[datetime] = None


class ComplianceViolationResponse(ComplianceViolationBase):
    id: UUID
    compliance_id: UUID
    organisation_id: UUID
    status: ViolationStatus
    details: Dict[str, Any] = {}
    acknowledged_by: Optional[UUID]
    acknowledged_at: Optional[datetime]
    action_taken: Optional[str]
    resolved_by: Optional[UUID]
    resolved_at: Optional[datetime]
    resolution_notes: Optional[str]
    detected_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ViolationActionRequest(BaseModel):
    action_taken: Optional[str] = None
    resolution_notes: Optional[str] = None


class ComplianceAuditResult(BaseModel):
    """Result of a compliance audit for an organisation."""
    organisation_id: UUID
    organisation_name: str
    district_name: str
    audit_timestamp: datetime
    
    # Worker compliance
    declared_workers: int
    registered_workers: int
    undeclared_workers: int
    worker_compliance_percentage: float
    
    # Overall scores
    compliance_score: float
    total_violations: int
    critical_violations: int
    high_violations: int
    medium_violations: int
    low_violations: int
    
    # Violations list
    violations: List[ComplianceViolationResponse] = []
    
    # Required actions
    immediate_actions_required: List[str] = []
    
    
class ComplianceSummary(BaseModel):
    """Summary of compliance across organisations."""
    total_organisations: int
    compliant_organisations: int
    non_compliant_organisations: int
    average_compliance_score: float
    total_active_violations: int
    critical_violations: int
    organisations_requiring_action: List[Dict[str, Any]] = []


class RuleDefinition(BaseModel):
    """Definition of a compliance rule from the Act."""
    rule_code: str
    rule_title: str
    chapter: str
    category: ComplianceCategory
    description: str
    requirements: List[str]
    penalties: List[str]
    applicable_when: str

