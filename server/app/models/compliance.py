"""Compliance and violation tracking models for Inter-State Migrant Workmen Act."""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Integer, Float, Boolean, Enum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from app.database import Base


class ViolationSeverity(str, PyEnum):
    """Severity levels for compliance violations."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ViolationStatus(str, PyEnum):
    """Status of a violation."""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    ACTION_TAKEN = "action_taken"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class ComplianceCategory(str, PyEnum):
    """Categories of compliance requirements."""
    REGISTRATION = "registration"
    LICENSING = "licensing"
    WORKER_DOCUMENTATION = "worker_documentation"
    WAGES_ALLOWANCES = "wages_allowances"
    WELFARE_FACILITIES = "welfare_facilities"
    RECORDS_REPORTING = "records_reporting"


class OrganisationCompliance(Base):
    """Tracks overall compliance status of an organisation."""
    
    __tablename__ = "organisation_compliance"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organisation_id = Column(UUID(as_uuid=True), ForeignKey("organisations.id"), nullable=False, unique=True)
    
    # Worker counts
    declared_worker_count = Column(Integer, default=0)
    registered_worker_count = Column(Integer, default=0)  # Workers with UMID in system
    
    # Registration details
    registration_number = Column(String(100), nullable=True)
    registration_date = Column(DateTime, nullable=True)
    registration_valid_until = Column(DateTime, nullable=True)
    registration_fee_paid = Column(Float, default=0.0)
    
    # License details (for contractor orgs)
    license_number = Column(String(100), nullable=True)
    license_valid_until = Column(DateTime, nullable=True)
    security_deposit_amount = Column(Float, default=0.0)
    
    # Facility compliance
    has_medical_facilities = Column(Boolean, default=False)
    has_canteen = Column(Boolean, nullable=True)  # Required if 100+ workers
    has_rest_rooms = Column(Boolean, default=False)
    has_creche = Column(Boolean, nullable=True)  # Required if 20+ women workers
    has_residential_accommodation = Column(Boolean, default=False)
    
    # Documentation compliance
    passbooks_issued = Column(Integer, default=0)
    annual_return_submitted = Column(Boolean, default=False)
    annual_return_date = Column(DateTime, nullable=True)
    
    # Overall status
    compliance_score = Column(Float, default=0.0)  # Percentage score
    last_audit_date = Column(DateTime, nullable=True)
    next_audit_due = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organisation = relationship("Organisation", backref="compliance")
    violations = relationship("ComplianceViolation", back_populates="compliance")


class ComplianceViolation(Base):
    """Individual violation records against an organisation."""
    
    __tablename__ = "compliance_violations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    compliance_id = Column(UUID(as_uuid=True), ForeignKey("organisation_compliance.id"), nullable=False)
    organisation_id = Column(UUID(as_uuid=True), ForeignKey("organisations.id"), nullable=False)
    
    # Violation details
    rule_code = Column(String(50), nullable=False)  # e.g., "RULE_21", "RULE_51"
    rule_title = Column(String(200), nullable=False)
    category = Column(Enum(ComplianceCategory), nullable=False)
    severity = Column(Enum(ViolationSeverity), default=ViolationSeverity.MEDIUM)
    status = Column(Enum(ViolationStatus), default=ViolationStatus.ACTIVE)
    
    # Description
    description = Column(Text, nullable=False)
    legal_reference = Column(Text, nullable=True)  # Full text of the rule
    recommended_action = Column(Text, nullable=True)
    potential_penalty = Column(Text, nullable=True)
    
    # Evidence/Details
    details = Column(JSONB, default=dict)  # Specific numbers, dates, etc.
    
    # Resolution tracking
    acknowledged_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    action_taken = Column(Text, nullable=True)
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    
    # Deadline for compliance
    compliance_deadline = Column(DateTime, nullable=True)
    
    # Timestamps
    detected_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    compliance = relationship("OrganisationCompliance", back_populates="violations")
    organisation = relationship("Organisation", backref="violations")

