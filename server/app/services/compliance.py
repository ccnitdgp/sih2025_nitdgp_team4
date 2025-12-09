"""Compliance checking service for Inter-State Migrant Workmen Act."""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.organisation import Organisation
from app.models.migrant import Migrant, MigrantStatus, Gender
from app.models.compliance import (
    OrganisationCompliance, ComplianceViolation,
    ViolationSeverity, ViolationStatus, ComplianceCategory
)
from app.models.district import District


# ============================================================================
# RULE DEFINITIONS FROM THE ACT
# ============================================================================

COMPLIANCE_RULES = {
    # Chapter I: Registration
    "RULE_3": {
        "title": "Application for Registration",
        "chapter": "Chapter I: Registration of Establishments",
        "category": ComplianceCategory.REGISTRATION,
        "description": "Principal Employer must register with the Registering Officer",
        "requirements": [
            "Submit application in Form I",
            "Submit within time fixed by Registering Officer"
        ],
        "penalties": [
            "Prosecution under Section 23 of the Act",
            "Imprisonment up to 3 months or fine up to ₹1,000 or both"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    "RULE_4": {
        "title": "Registration Fees Not Paid",
        "chapter": "Chapter I: Registration of Establishments",
        "category": ComplianceCategory.REGISTRATION,
        "description": "Registration fees not paid as per worker count",
        "requirements": [
            "Up to 20 workers: ₹60",
            "21-50 workers: ₹150",
            "51-100 workers: ₹300",
            "101-200 workers: ₹600",
            "201-400 workers: ₹1,200",
            "More than 400: ₹1,500"
        ],
        "penalties": [
            "Registration may be cancelled",
            "Prosecution under Section 23"
        ],
        "severity": ViolationSeverity.MEDIUM,
    },
    
    # Chapter II: Licensing
    "RULE_10": {
        "title": "Security Deposit Not Made",
        "chapter": "Chapter II: Licensing of Contractors",
        "category": ComplianceCategory.LICENSING,
        "description": "Contractor must deposit ₹20 per workman as security",
        "requirements": [
            "Security deposit of ₹20 per workman employed",
            "To cover unpaid wages or welfare expenses"
        ],
        "penalties": [
            "License may be revoked",
            "Contractor liable for all unpaid dues"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    "RULE_11": {
        "title": "License Expired or Not Renewed",
        "chapter": "Chapter II: Licensing of Contractors",
        "category": ComplianceCategory.LICENSING,
        "description": "License must be renewed before expiry",
        "requirements": [
            "License valid for 12 months",
            "Renewal application in Form IX, 30 days before expiry"
        ],
        "penalties": [
            "Illegal employment of workers",
            "Prosecution under Section 23",
            "Fine up to ₹1,000 per day of violation"
        ],
        "severity": ViolationSeverity.CRITICAL,
    },
    
    # Chapter III: Worker Documentation
    "RULE_21": {
        "title": "Worker Particulars Not Submitted",
        "chapter": "Chapter III: Duties of Contractor",
        "category": ComplianceCategory.WORKER_DOCUMENTATION,
        "description": "Particulars of every migrant workman must be submitted within 15 days",
        "requirements": [
            "Submit in Form X within 15 days of recruitment",
            "Send to Principal Employer and Inspector"
        ],
        "penalties": [
            "Fine up to ₹500 per worker",
            "Prosecution for willful non-compliance"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    "RULE_23": {
        "title": "Passbook Not Issued to Workers",
        "chapter": "Chapter III: Duties of Contractor",
        "category": ComplianceCategory.WORKER_DOCUMENTATION,
        "description": "Every migrant workman must be issued a Passbook in Form XI",
        "requirements": [
            "Passbook in Hindi, English, and worker's language",
            "Must contain: establishment details, employment period, wages, allowances"
        ],
        "penalties": [
            "Fine up to ₹500 per worker without passbook",
            "Prosecution under Section 25"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    
    # Chapter IV: Wages and Allowances
    "RULE_51": {
        "title": "Wage Parity Violation",
        "chapter": "Chapter IV: Wages and Allowances",
        "category": ComplianceCategory.WAGES_ALLOWANCES,
        "description": "Wages must be equal to local workmen for same work",
        "requirements": [
            "Same wage rates as local workers",
            "Same holidays and hours of work"
        ],
        "penalties": [
            "Payment of wage difference with interest",
            "Fine up to ₹1,000",
            "Prosecution under Section 25"
        ],
        "severity": ViolationSeverity.CRITICAL,
    },
    "RULE_53": {
        "title": "Displacement Allowance Not Paid",
        "chapter": "Chapter IV: Wages and Allowances",
        "category": ComplianceCategory.WAGES_ALLOWANCES,
        "description": "Displacement allowance (50% of monthly wages or ₹75) not paid",
        "requirements": [
            "50% of monthly wages OR ₹75, whichever is higher",
            "Must be paid at time of recruitment",
            "Non-refundable, separate from wages"
        ],
        "penalties": [
            "Payment of allowance with 25% penalty",
            "Fine up to ₹500 per worker"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    "RULE_54": {
        "title": "Journey Allowance Not Provided",
        "chapter": "Chapter IV: Wages and Allowances",
        "category": ComplianceCategory.WAGES_ALLOWANCES,
        "description": "Journey fare and wages during travel not provided",
        "requirements": [
            "Second Class train fare or ordinary bus fare",
            "Wages for travel period as if on duty",
            "Both to and from place of work"
        ],
        "penalties": [
            "Payment of travel costs with penalty",
            "Fine up to ₹500 per worker"
        ],
        "severity": ViolationSeverity.MEDIUM,
    },
    
    # Chapter V: Welfare Facilities
    "RULE_36": {
        "title": "Medical Facilities Not Provided",
        "chapter": "Chapter V: Welfare Facilities",
        "category": ComplianceCategory.WELFARE_FACILITIES,
        "description": "Medical facilities for workers and families not provided",
        "requirements": [
            "Medical facilities for workmen and families",
            "Reimbursement of hospitalization charges",
            "First aid boxes as per Rule 37"
        ],
        "penalties": [
            "Fine up to ₹2,000",
            "License suspension",
            "Criminal prosecution for serious neglect"
        ],
        "severity": ViolationSeverity.CRITICAL,
    },
    "RULE_41": {
        "title": "Canteen Not Provided (100+ Workers)",
        "chapter": "Chapter V: Welfare Facilities",
        "category": ComplianceCategory.WELFARE_FACILITIES,
        "description": "Canteen mandatory if employing 100 or more workmen",
        "requirements": [
            "Mandatory if 100+ workers",
            "Must be provided within 60 days",
            "Run on no-profit, no-loss basis"
        ],
        "penalties": [
            "Fine up to ₹1,000 per month of non-compliance",
            "License suspension"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    "RULE_42": {
        "title": "Rest Rooms Not Provided",
        "chapter": "Chapter V: Welfare Facilities",
        "category": ComplianceCategory.WELFARE_FACILITIES,
        "description": "Rest rooms not provided for workers halting at night",
        "requirements": [
            "Separate for men and women",
            "Adequate ventilation and lighting"
        ],
        "penalties": [
            "Fine up to ₹500",
            "Direction to provide within 15 days"
        ],
        "severity": ViolationSeverity.MEDIUM,
    },
    "RULE_44": {
        "title": "Crèche Not Provided (20+ Women Workers)",
        "chapter": "Chapter V: Welfare Facilities",
        "category": ComplianceCategory.WELFARE_FACILITIES,
        "description": "Crèche mandatory if 20 or more women are employed",
        "requirements": [
            "Mandatory if 20+ women workers",
            "Clean rooms with bedding",
            "Milk and refreshments for children"
        ],
        "penalties": [
            "Fine up to ₹1,000",
            "Direction to provide within 30 days"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    "RULE_45": {
        "title": "Residential Accommodation Not Provided",
        "chapter": "Chapter V: Welfare Facilities",
        "category": ComplianceCategory.WELFARE_FACILITIES,
        "description": "Suitable accommodation not provided within 15 days of arrival",
        "requirements": [
            "Suitable accommodation for workers and families",
            "Must be provided within 15 days of arrival",
            "Must be provided free of charge"
        ],
        "penalties": [
            "Fine up to ₹1,000",
            "Payment of accommodation costs to workers"
        ],
        "severity": ViolationSeverity.HIGH,
    },
    
    # Chapter VI: Records and Reporting
    "RULE_48": {
        "title": "Required Registers Not Maintained",
        "chapter": "Chapter VI: Registers and Records",
        "category": ComplianceCategory.RECORDS_REPORTING,
        "description": "Mandatory registers not maintained",
        "requirements": [
            "Register of Persons Employed (Form XIII)",
            "Muster Roll (Form XVI)",
            "Register of Wages (Form XVII)",
            "Register of Deductions (Form XIX)",
            "Register of Fines (Form XX)",
            "Register of Advances (Form XXI)",
            "Register of Overtime (Form XXII)"
        ],
        "penalties": [
            "Fine up to ₹500 per missing register",
            "Prosecution under Section 25"
        ],
        "severity": ViolationSeverity.MEDIUM,
    },
    "RULE_50": {
        "title": "Annual Return Not Submitted",
        "chapter": "Chapter VI: Registers and Records",
        "category": ComplianceCategory.RECORDS_REPORTING,
        "description": "Annual return not submitted by February 15th",
        "requirements": [
            "Contractor: Form XXIV (duplicate) by Feb 15",
            "Principal Employer: Form XXV by Feb 15"
        ],
        "penalties": [
            "Fine up to ₹1,000",
            "Registration/License may be cancelled"
        ],
        "severity": ViolationSeverity.HIGH,
    },
}


def get_required_registration_fee(worker_count: int) -> float:
    """Get required registration fee based on worker count."""
    if worker_count <= 20:
        return 60.0
    elif worker_count <= 50:
        return 150.0
    elif worker_count <= 100:
        return 300.0
    elif worker_count <= 200:
        return 600.0
    elif worker_count <= 400:
        return 1200.0
    else:
        return 1500.0


def get_required_security_deposit(worker_count: int) -> float:
    """Get required security deposit (₹20 per worker)."""
    return worker_count * 20.0


def run_compliance_audit(
    db: Session,
    organisation_id: UUID
) -> Tuple[OrganisationCompliance, List[ComplianceViolation]]:
    """
    Run a full compliance audit for an organisation.
    Returns compliance record and list of violations.
    """
    org = db.query(Organisation).filter(Organisation.id == organisation_id).first()
    if not org:
        raise ValueError("Organisation not found")
    
    # Get or create compliance record
    compliance = db.query(OrganisationCompliance).filter(
        OrganisationCompliance.organisation_id == organisation_id
    ).first()
    
    if not compliance:
        compliance = OrganisationCompliance(organisation_id=organisation_id)
        db.add(compliance)
        db.flush()
    
    # Get actual worker count from migrants table
    registered_workers = db.query(func.count(Migrant.id)).filter(
        Migrant.organisation_id == organisation_id,
        Migrant.status == MigrantStatus.ACTIVE
    ).scalar() or 0
    
    compliance.registered_worker_count = registered_workers
    
    # Count women workers
    women_workers = db.query(func.count(Migrant.id)).filter(
        Migrant.organisation_id == organisation_id,
        Migrant.status == MigrantStatus.ACTIVE,
        Migrant.gender == Gender.FEMALE
    ).scalar() or 0
    
    violations = []
    
    # Clear existing active violations for re-audit
    db.query(ComplianceViolation).filter(
        ComplianceViolation.organisation_id == organisation_id,
        ComplianceViolation.status == ViolationStatus.ACTIVE
    ).delete()
    
    # ========================================================================
    # CHECK 1: Worker Documentation (Rule 21)
    # ========================================================================
    if compliance.declared_worker_count > 0:
        undeclared = compliance.declared_worker_count - registered_workers
        if undeclared > 0:
            violation = create_violation(
                db, compliance, org,
                "RULE_21",
                f"{undeclared} workers declared but not registered in system. "
                f"Declared: {compliance.declared_worker_count}, Registered: {registered_workers}",
                {
                    "declared_count": compliance.declared_worker_count,
                    "registered_count": registered_workers,
                    "undeclared_count": undeclared,
                    "compliance_percentage": round((registered_workers / compliance.declared_worker_count) * 100, 1)
                }
            )
            violations.append(violation)
    
    # ========================================================================
    # CHECK 2: Passbooks (Rule 23)
    # ========================================================================
    if registered_workers > 0:
        workers_without_passbook = registered_workers - compliance.passbooks_issued
        if workers_without_passbook > 0:
            violation = create_violation(
                db, compliance, org,
                "RULE_23",
                f"{workers_without_passbook} workers do not have passbooks issued. "
                f"Total workers: {registered_workers}, Passbooks issued: {compliance.passbooks_issued}",
                {
                    "total_workers": registered_workers,
                    "passbooks_issued": compliance.passbooks_issued,
                    "missing_passbooks": workers_without_passbook
                }
            )
            violations.append(violation)
    
    # ========================================================================
    # CHECK 3: Registration Fee (Rule 4)
    # ========================================================================
    worker_count = max(compliance.declared_worker_count, registered_workers)
    if worker_count > 0:
        required_fee = get_required_registration_fee(worker_count)
        if compliance.registration_fee_paid < required_fee:
            violation = create_violation(
                db, compliance, org,
                "RULE_4",
                f"Registration fee insufficient. Required: ₹{required_fee}, Paid: ₹{compliance.registration_fee_paid}",
                {
                    "worker_count": worker_count,
                    "required_fee": required_fee,
                    "paid_fee": compliance.registration_fee_paid,
                    "shortfall": required_fee - compliance.registration_fee_paid
                }
            )
            violations.append(violation)
    
    # ========================================================================
    # CHECK 4: Security Deposit (Rule 10)
    # ========================================================================
    if worker_count > 0:
        required_deposit = get_required_security_deposit(worker_count)
        if compliance.security_deposit_amount < required_deposit:
            violation = create_violation(
                db, compliance, org,
                "RULE_10",
                f"Security deposit insufficient. Required: ₹{required_deposit} (₹20 × {worker_count} workers), "
                f"Deposited: ₹{compliance.security_deposit_amount}",
                {
                    "worker_count": worker_count,
                    "required_deposit": required_deposit,
                    "actual_deposit": compliance.security_deposit_amount,
                    "shortfall": required_deposit - compliance.security_deposit_amount
                }
            )
            violations.append(violation)
    
    # ========================================================================
    # CHECK 5: License Validity (Rule 11)
    # ========================================================================
    if compliance.license_valid_until:
        if compliance.license_valid_until < datetime.utcnow():
            violation = create_violation(
                db, compliance, org,
                "RULE_11",
                f"License expired on {compliance.license_valid_until.strftime('%Y-%m-%d')}. "
                f"Renewal required immediately.",
                {
                    "license_expiry": compliance.license_valid_until.isoformat(),
                    "days_overdue": (datetime.utcnow() - compliance.license_valid_until).days
                }
            )
            violations.append(violation)
        elif compliance.license_valid_until < datetime.utcnow() + timedelta(days=30):
            # Warning: License expiring within 30 days
            violation = create_violation(
                db, compliance, org,
                "RULE_11",
                f"License expiring on {compliance.license_valid_until.strftime('%Y-%m-%d')}. "
                f"Submit renewal application in Form IX immediately.",
                {
                    "license_expiry": compliance.license_valid_until.isoformat(),
                    "days_until_expiry": (compliance.license_valid_until - datetime.utcnow()).days
                },
                severity_override=ViolationSeverity.HIGH
            )
            violations.append(violation)
    
    # ========================================================================
    # CHECK 6: Medical Facilities (Rule 36)
    # ========================================================================
    if worker_count > 0 and not compliance.has_medical_facilities:
        violation = create_violation(
            db, compliance, org,
            "RULE_36",
            "Medical facilities not provided for workers and their families. "
            "First aid boxes and hospitalization reimbursement required.",
            {"worker_count": worker_count}
        )
        violations.append(violation)
    
    # ========================================================================
    # CHECK 7: Canteen (Rule 41) - Required if 100+ workers
    # ========================================================================
    if worker_count >= 100 and compliance.has_canteen == False:
        violation = create_violation(
            db, compliance, org,
            "RULE_41",
            f"Canteen not provided. Mandatory for establishments with 100+ workers. "
            f"Current workers: {worker_count}",
            {"worker_count": worker_count, "threshold": 100}
        )
        violations.append(violation)
    
    # ========================================================================
    # CHECK 8: Rest Rooms (Rule 42)
    # ========================================================================
    if worker_count > 0 and not compliance.has_rest_rooms:
        violation = create_violation(
            db, compliance, org,
            "RULE_42",
            "Rest rooms not provided for workers halting at night. "
            "Separate facilities for men and women required.",
            {"worker_count": worker_count}
        )
        violations.append(violation)
    
    # ========================================================================
    # CHECK 9: Crèche (Rule 44) - Required if 20+ women workers
    # ========================================================================
    if women_workers >= 20 and compliance.has_creche == False:
        violation = create_violation(
            db, compliance, org,
            "RULE_44",
            f"Crèche not provided. Mandatory when 20+ women are employed. "
            f"Current women workers: {women_workers}",
            {"women_workers": women_workers, "threshold": 20}
        )
        violations.append(violation)
    
    # ========================================================================
    # CHECK 10: Residential Accommodation (Rule 45)
    # ========================================================================
    if worker_count > 0 and not compliance.has_residential_accommodation:
        violation = create_violation(
            db, compliance, org,
            "RULE_45",
            "Residential accommodation not provided. Must be provided free of charge "
            "within 15 days of worker arrival.",
            {"worker_count": worker_count}
        )
        violations.append(violation)
    
    # ========================================================================
    # CHECK 11: Annual Return (Rule 50)
    # ========================================================================
    current_year = datetime.utcnow().year
    feb_15_deadline = datetime(current_year, 2, 15)
    
    if datetime.utcnow() > feb_15_deadline:
        if not compliance.annual_return_submitted or (
            compliance.annual_return_date and 
            compliance.annual_return_date.year < current_year
        ):
            violation = create_violation(
                db, compliance, org,
                "RULE_50",
                f"Annual return for {current_year-1} not submitted. "
                f"Deadline was February 15, {current_year}.",
                {
                    "deadline": feb_15_deadline.isoformat(),
                    "year": current_year - 1
                }
            )
            violations.append(violation)
    
    # ========================================================================
    # Calculate compliance score
    # ========================================================================
    total_checks = 11
    violations_count = len(violations)
    compliance.compliance_score = round(((total_checks - violations_count) / total_checks) * 100, 1)
    compliance.last_audit_date = datetime.utcnow()
    compliance.next_audit_due = datetime.utcnow() + timedelta(days=30)
    
    db.commit()
    
    return compliance, violations


def create_violation(
    db: Session,
    compliance: OrganisationCompliance,
    org: Organisation,
    rule_code: str,
    description: str,
    details: Dict[str, Any],
    severity_override: Optional[ViolationSeverity] = None
) -> ComplianceViolation:
    """Create a compliance violation record."""
    rule = COMPLIANCE_RULES.get(rule_code, {})
    
    violation = ComplianceViolation(
        compliance_id=compliance.id,
        organisation_id=org.id,
        rule_code=rule_code,
        rule_title=rule.get("title", rule_code),
        category=rule.get("category", ComplianceCategory.RECORDS_REPORTING),
        severity=severity_override or rule.get("severity", ViolationSeverity.MEDIUM),
        status=ViolationStatus.ACTIVE,
        description=description,
        legal_reference=f"{rule.get('chapter', '')}\n\nRequirements:\n" + 
                       "\n".join(f"• {r}" for r in rule.get("requirements", [])),
        recommended_action="Immediate compliance required. " + 
                          "\n".join(rule.get("requirements", [])),
        potential_penalty="\n".join(f"• {p}" for p in rule.get("penalties", [])),
        details=details,
        compliance_deadline=datetime.utcnow() + timedelta(days=15),
    )
    
    db.add(violation)
    db.flush()
    
    return violation


def get_compliance_summary(
    db: Session,
    district_id: Optional[UUID] = None
) -> Dict[str, Any]:
    """Get compliance summary across organisations."""
    query = db.query(Organisation)
    
    if district_id:
        query = query.filter(Organisation.district_id == district_id)
    
    organisations = query.all()
    
    total_orgs = len(organisations)
    compliant = 0
    non_compliant = 0
    total_score = 0.0
    total_violations = 0
    critical_count = 0
    orgs_requiring_action = []
    
    for org in organisations:
        compliance = db.query(OrganisationCompliance).filter(
            OrganisationCompliance.organisation_id == org.id
        ).first()
        
        if compliance:
            total_score += compliance.compliance_score
            
            active_violations = db.query(ComplianceViolation).filter(
                ComplianceViolation.organisation_id == org.id,
                ComplianceViolation.status == ViolationStatus.ACTIVE
            ).all()
            
            total_violations += len(active_violations)
            critical = sum(1 for v in active_violations if v.severity == ViolationSeverity.CRITICAL)
            critical_count += critical
            
            if compliance.compliance_score >= 80:
                compliant += 1
            else:
                non_compliant += 1
                orgs_requiring_action.append({
                    "organisation_id": str(org.id),
                    "organisation_name": org.name,
                    "compliance_score": compliance.compliance_score,
                    "active_violations": len(active_violations),
                    "critical_violations": critical
                })
        else:
            non_compliant += 1
            orgs_requiring_action.append({
                "organisation_id": str(org.id),
                "organisation_name": org.name,
                "compliance_score": 0,
                "active_violations": 0,
                "critical_violations": 0,
                "note": "No compliance audit performed"
            })
    
    return {
        "total_organisations": total_orgs,
        "compliant_organisations": compliant,
        "non_compliant_organisations": non_compliant,
        "average_compliance_score": round(total_score / total_orgs, 1) if total_orgs > 0 else 0,
        "total_active_violations": total_violations,
        "critical_violations": critical_count,
        "organisations_requiring_action": sorted(
            orgs_requiring_action, 
            key=lambda x: x.get("compliance_score", 0)
        )
    }

