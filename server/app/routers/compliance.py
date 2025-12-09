"""Compliance router for Inter-State Migrant Workmen Act compliance checking."""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.deps import AdminUser
from app.models.user import UserRole
from app.models.organisation import Organisation
from app.models.compliance import (
    OrganisationCompliance, ComplianceViolation,
    ViolationSeverity, ViolationStatus, ComplianceCategory
)
from app.models.district import District
from app.schemas.compliance import (
    OrganisationComplianceCreate, OrganisationComplianceUpdate,
    OrganisationComplianceResponse, ComplianceViolationResponse,
    ViolationActionRequest, ComplianceAuditResult, ComplianceSummary,
    RuleDefinition
)
from app.services.compliance import (
    run_compliance_audit, get_compliance_summary, COMPLIANCE_RULES
)
from app.services.auth import get_district_scope

router = APIRouter()


@router.post("/audit/{organisation_id}", response_model=ComplianceAuditResult)
def audit_organisation(
    organisation_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Run a compliance audit for an organisation.
    Checks against all rules in the Inter-State Migrant Workmen Act.
    Only Admin and SuperAdmin can run audits.
    """
    org = db.query(Organisation).filter(Organisation.id == organisation_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    # Check district access
    scope = get_district_scope(current_user)
    if scope and org.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this organisation",
        )
    
    district = db.query(District).filter(District.id == org.district_id).first()
    
    # Run audit
    compliance, violations = run_compliance_audit(db, organisation_id)
    
    # Count by severity
    critical = sum(1 for v in violations if v.severity == ViolationSeverity.CRITICAL)
    high = sum(1 for v in violations if v.severity == ViolationSeverity.HIGH)
    medium = sum(1 for v in violations if v.severity == ViolationSeverity.MEDIUM)
    low = sum(1 for v in violations if v.severity == ViolationSeverity.LOW)
    
    # Generate immediate actions
    immediate_actions = []
    for v in violations:
        if v.severity in [ViolationSeverity.CRITICAL, ViolationSeverity.HIGH]:
            immediate_actions.append(f"[{v.rule_code}] {v.rule_title}: {v.recommended_action}")
    
    # Calculate worker compliance
    declared = compliance.declared_worker_count or 0
    registered = compliance.registered_worker_count or 0
    undeclared = max(0, declared - registered)
    worker_compliance_pct = (registered / declared * 100) if declared > 0 else 100.0
    
    return ComplianceAuditResult(
        organisation_id=org.id,
        organisation_name=org.name,
        district_name=district.name if district else "Unknown",
        audit_timestamp=datetime.utcnow(),
        declared_workers=declared,
        registered_workers=registered,
        undeclared_workers=undeclared,
        worker_compliance_percentage=round(worker_compliance_pct, 1),
        compliance_score=compliance.compliance_score,
        total_violations=len(violations),
        critical_violations=critical,
        high_violations=high,
        medium_violations=medium,
        low_violations=low,
        violations=[ComplianceViolationResponse.model_validate(v) for v in violations],
        immediate_actions_required=immediate_actions,
    )


@router.get("/summary", response_model=ComplianceSummary)
def get_summary(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    district_id: Optional[UUID] = Query(None),
):
    """
    Get compliance summary across all organisations.
    SuperAdmin sees state-wide, Admin sees their district.
    """
    scope = get_district_scope(current_user)
    if scope:
        district_id = scope
    
    summary = get_compliance_summary(db, district_id)
    return ComplianceSummary(**summary)


@router.get("/organisations/{organisation_id}", response_model=OrganisationComplianceResponse)
def get_organisation_compliance(
    organisation_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Get compliance status for a specific organisation."""
    org = db.query(Organisation).filter(Organisation.id == organisation_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    scope = get_district_scope(current_user)
    if scope and org.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    compliance = db.query(OrganisationCompliance).filter(
        OrganisationCompliance.organisation_id == organisation_id
    ).first()
    
    if not compliance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No compliance record found. Run an audit first.",
        )
    
    return compliance


@router.put("/organisations/{organisation_id}", response_model=OrganisationComplianceResponse)
def update_organisation_compliance(
    organisation_id: UUID,
    compliance_data: OrganisationComplianceUpdate,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """
    Update compliance information for an organisation.
    This is how you record what the organisation has declared/provided.
    """
    org = db.query(Organisation).filter(Organisation.id == organisation_id).first()
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organisation not found",
        )
    
    scope = get_district_scope(current_user)
    if scope and org.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    compliance = db.query(OrganisationCompliance).filter(
        OrganisationCompliance.organisation_id == organisation_id
    ).first()
    
    if not compliance:
        compliance = OrganisationCompliance(organisation_id=organisation_id)
        db.add(compliance)
    
    update_data = compliance_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(compliance, field, value)
    
    db.commit()
    db.refresh(compliance)
    
    return compliance


@router.get("/violations", response_model=List[ComplianceViolationResponse])
def list_violations(
    current_user: AdminUser,
    db: Session = Depends(get_db),
    organisation_id: Optional[UUID] = Query(None),
    severity: Optional[ViolationSeverity] = Query(None),
    status_filter: Optional[ViolationStatus] = Query(None, alias="status"),
    category: Optional[ComplianceCategory] = Query(None),
    district_id: Optional[UUID] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List compliance violations with filters."""
    query = db.query(ComplianceViolation).join(Organisation)
    
    scope = get_district_scope(current_user)
    if scope:
        query = query.filter(Organisation.district_id == scope)
    elif district_id:
        query = query.filter(Organisation.district_id == district_id)
    
    if organisation_id:
        query = query.filter(ComplianceViolation.organisation_id == organisation_id)
    
    if severity:
        query = query.filter(ComplianceViolation.severity == severity)
    
    if status_filter:
        query = query.filter(ComplianceViolation.status == status_filter)
    
    if category:
        query = query.filter(ComplianceViolation.category == category)
    
    violations = query.order_by(
        ComplianceViolation.severity.desc(),
        ComplianceViolation.detected_at.desc()
    ).offset(skip).limit(limit).all()
    
    return violations


@router.get("/violations/{violation_id}", response_model=ComplianceViolationResponse)
def get_violation(
    violation_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Get a specific violation by ID."""
    violation = db.query(ComplianceViolation).filter(
        ComplianceViolation.id == violation_id
    ).first()
    
    if not violation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Violation not found",
        )
    
    org = db.query(Organisation).filter(Organisation.id == violation.organisation_id).first()
    scope = get_district_scope(current_user)
    if scope and org and org.district_id != scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )
    
    return violation


@router.post("/violations/{violation_id}/acknowledge")
def acknowledge_violation(
    violation_id: UUID,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Acknowledge a violation (mark as seen/reviewed)."""
    violation = db.query(ComplianceViolation).filter(
        ComplianceViolation.id == violation_id
    ).first()
    
    if not violation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Violation not found",
        )
    
    violation.status = ViolationStatus.ACKNOWLEDGED
    violation.acknowledged_by = current_user.id
    violation.acknowledged_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Violation acknowledged"}


@router.post("/violations/{violation_id}/action")
def record_action_taken(
    violation_id: UUID,
    action_data: ViolationActionRequest,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Record action taken on a violation."""
    violation = db.query(ComplianceViolation).filter(
        ComplianceViolation.id == violation_id
    ).first()
    
    if not violation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Violation not found",
        )
    
    violation.status = ViolationStatus.ACTION_TAKEN
    violation.action_taken = action_data.action_taken
    db.commit()
    
    return {"message": "Action recorded"}


@router.post("/violations/{violation_id}/resolve")
def resolve_violation(
    violation_id: UUID,
    action_data: ViolationActionRequest,
    current_user: AdminUser,
    db: Session = Depends(get_db),
):
    """Mark a violation as resolved."""
    violation = db.query(ComplianceViolation).filter(
        ComplianceViolation.id == violation_id
    ).first()
    
    if not violation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Violation not found",
        )
    
    violation.status = ViolationStatus.RESOLVED
    violation.resolved_by = current_user.id
    violation.resolved_at = datetime.utcnow()
    violation.resolution_notes = action_data.resolution_notes
    db.commit()
    
    return {"message": "Violation resolved"}


@router.get("/rules", response_model=List[RuleDefinition])
def list_compliance_rules(
    current_user: AdminUser,
    category: Optional[ComplianceCategory] = Query(None),
):
    """
    Get all compliance rules from the Inter-State Migrant Workmen Act.
    Useful for reference when reviewing violations.
    """
    rules = []
    
    for code, rule in COMPLIANCE_RULES.items():
        if category and rule.get("category") != category:
            continue
        
        rules.append(RuleDefinition(
            rule_code=code,
            rule_title=rule["title"],
            chapter=rule["chapter"],
            category=rule["category"],
            description=rule["description"],
            requirements=rule["requirements"],
            penalties=rule["penalties"],
            applicable_when=rule.get("applicable_when", "Always applicable"),
        ))
    
    return rules


@router.get("/rules/{rule_code}", response_model=RuleDefinition)
def get_rule_details(
    rule_code: str,
    current_user: AdminUser,
):
    """Get details of a specific compliance rule."""
    rule = COMPLIANCE_RULES.get(rule_code.upper())
    
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rule {rule_code} not found",
        )
    
    return RuleDefinition(
        rule_code=rule_code.upper(),
        rule_title=rule["title"],
        chapter=rule["chapter"],
        category=rule["category"],
        description=rule["description"],
        requirements=rule["requirements"],
        penalties=rule["penalties"],
        applicable_when=rule.get("applicable_when", "Always applicable"),
    )

