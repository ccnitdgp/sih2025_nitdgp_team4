"""
Demo Seed Script for UMID Health System
========================================

This creates a demo setup where:

Users:
- Super Admin: Kerala State Health Admin
- District Admin: Krushnali Biradar (Ernakulam/Kochi)
- Doctor: Dr. Rajesh Menon
- Org User: Manas Nanivadekar (DreamWorks Limited)

Organisation:
- DreamWorks Limited with 10 existing workers
- Declared only 10 workers (will add more during demo to trigger compliance)

Demo Flows (to be executed via API):
FLOW 1 - Healthcare: Doctor creates NEW migrant UMID → Consultation → Disease detected → Geofence
FLOW 2 - Compliance: Organisation has undeclared workers → ISMWA violations
"""

import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine, Base
from app.models.district import District
from app.models.user import User, UserRole
from app.models.organisation import Organisation
from app.models.migrant import Migrant, Gender, MigrantStatus
from app.models.doctor_profile import DoctorProfile
from app.models.compliance import OrganisationCompliance, ComplianceViolation, ViolationSeverity, ViolationStatus, ComplianceCategory
from app.services.auth import hash_password
from app.services.umid import generate_umid


# Kochi/Ernakulam coordinates (center point)
KOCHI_LAT = 9.9312
KOCHI_LNG = 76.2673


def clear_database(db):
    """Clear all existing data."""
    print("Clearing existing data...")
    
    from app.models.alert import Alert
    from app.models.location_log import LocationLog
    from app.models.geofence import Geofence
    from app.models.consultation import Consultation
    
    # Delete in order of dependencies
    db.query(Alert).delete()
    db.query(LocationLog).delete()
    db.query(Geofence).delete()
    db.query(ComplianceViolation).delete()
    db.query(OrganisationCompliance).delete()
    db.query(Consultation).delete()
    db.query(Migrant).delete()
    db.query(DoctorProfile).delete()
    db.query(User).filter(User.role != UserRole.SUPER_ADMIN).delete()
    db.query(Organisation).delete()
    db.query(District).delete()
    db.query(User).delete()
    
    db.commit()
    print("Database cleared.\n")


def seed_districts(db):
    """Seed Kerala districts."""
    print("Seeding districts...")
    
    districts_data = [
        ("Ernakulam", "EKM", "Kerala"),
        ("Thiruvananthapuram", "TVM", "Kerala"),
        ("Kozhikode", "KZH", "Kerala"),
    ]
    
    districts = {}
    for name, code, state in districts_data:
        district = District(name=name, code=code, state=state)
        db.add(district)
        db.flush()
        districts[code] = district
        print(f"  Created district: {name} ({code})")
    
    db.commit()
    print("Districts seeded.\n")
    return districts


def seed_super_admin(db):
    """Seed state-level super admin."""
    print("Seeding Super Admin...")
    
    admin = User(
        name="Kerala State Health Admin",
        phone="9999999999",
        password_hash=hash_password("admin123"),
        role=UserRole.SUPER_ADMIN,
    )
    db.add(admin)
    db.commit()
    print(f"  ✓ Super Admin: 9999999999 / admin123")
    return admin


def seed_krushnali_admin(db, district):
    """Seed Krushnali Biradar as Kochi district admin."""
    print("Seeding District Admin (Krushnali Biradar)...")
    
    admin = User(
        name="Krushnali Biradar",
        phone="9136912135",
        password_hash=hash_password("admin123"),
        role=UserRole.ADMIN,
        district_id=district.id,
    )
    db.add(admin)
    db.commit()
    print(f"  ✓ District Admin: Krushnali Biradar")
    print(f"    Phone: 9136912135 / admin123")
    print(f"    District: Ernakulam (Kochi)")
    return admin


def seed_doctor(db, district):
    """Seed a doctor in Kochi."""
    print("Seeding Doctor...")
    
    doctor_user = User(
        name="Dr. Rajesh Menon",
        phone="9700000001",
        password_hash=hash_password("doctor123"),
        role=UserRole.DOCTOR,
        district_id=district.id,
    )
    db.add(doctor_user)
    db.flush()
    
    doctor_profile = DoctorProfile(
        user_id=doctor_user.id,
        registration_no="KMC12345",
        specialization="General Medicine",
        qualification="MBBS, MD",
        hospital_name="Kochi Government Hospital",
    )
    db.add(doctor_profile)
    db.commit()
    
    print(f"  ✓ Doctor: Dr. Rajesh Menon")
    print(f"    Phone: 9700000001 / doctor123")
    print(f"    Registration: KMC12345")
    return doctor_user


def seed_dreamworks_organisation(db, district):
    """Seed DreamWorks Limited organisation with Manas as owner."""
    print("Seeding Organisation: DreamWorks Limited...")
    
    org = Organisation(
        name="DreamWorks Limited",
        registration_no="KL-EKM-2024-001",
        contact_person="Manas Nanivadekar",
        contact_phone="8104030064",
        contact_email="manas@dreamworks.com",
        address="Industrial Area, Kakkanad, Kochi, Kerala",
        district_id=district.id,
    )
    db.add(org)
    db.flush()
    
    # Create org user for Manas
    org_user = User(
        name="Manas Nanivadekar",
        phone="8104030064",
        password_hash=hash_password("org123"),
        role=UserRole.ORG_USER,
        district_id=district.id,
        organisation_id=org.id,
    )
    db.add(org_user)
    db.commit()
    
    print(f"  ✓ Organisation: DreamWorks Limited")
    print(f"    Owner: Manas Nanivadekar")
    print(f"    Phone: 8104030064 / org123")
    print(f"    Location: Kakkanad, Kochi")
    return org, org_user


def seed_existing_workers(db, org, district, doctor, count=10):
    """Seed some existing workers under DreamWorks."""
    print(f"Seeding {count} existing workers...")
    
    workers = []
    worker_names = [
        ("Ramesh Kumar", Gender.MALE),
        ("Suresh Yadav", Gender.MALE),
        ("Anil Singh", Gender.MALE),
        ("Vijay Sharma", Gender.MALE),
        ("Rajesh Verma", Gender.MALE),
        ("Deepak Gupta", Gender.MALE),
        ("Manoj Tiwari", Gender.MALE),
        ("Sunita Devi", Gender.FEMALE),
        ("Geeta Kumari", Gender.FEMALE),
        ("Lakshmi Prasad", Gender.FEMALE),
    ]
    
    for i, (name, gender) in enumerate(worker_names[:count]):
        umid = generate_umid(db)
        phone = f"91000000{i:02d}"
        
        migrant = Migrant(
            umid=umid,
            name=name,
            age=25 + (i % 20),
            gender=gender,
            phone=phone,
            medical_history={"blood_group": "O+", "allergies": []},
            current_diseases=[],
            is_quarantined=False,
            status=MigrantStatus.ACTIVE,
            district_id=district.id,
            organisation_id=org.id,
            created_by=doctor.id,
        )
        db.add(migrant)
        workers.append(migrant)
    
    db.commit()
    print(f"  ✓ Created {count} workers with UMID IDs")
    return workers


def setup_compliance_record(db, org):
    """Set up compliance record for organisation - declared 10 workers."""
    print("Setting up compliance record...")
    
    compliance = OrganisationCompliance(
        organisation_id=org.id,
        declared_worker_count=10,
        registered_worker_count=10,
        registration_number="KL-EKM-2024-001",
        registration_date=datetime.utcnow() - timedelta(days=180),
        registration_valid_until=datetime.utcnow() + timedelta(days=185),
        registration_fee_paid=30.0,
        license_number="LIC-2024-DW-001",
        license_valid_until=datetime.utcnow() + timedelta(days=180),
        security_deposit_amount=200.0,
        has_medical_facilities=True,
        has_canteen=False,
        has_rest_rooms=True,
        has_creche=False,
        has_residential_accommodation=True,
        passbooks_issued=10,
        annual_return_submitted=True,
        annual_return_date=datetime.utcnow() - timedelta(days=30),
        compliance_score=100.0,
    )
    db.add(compliance)
    db.commit()
    
    print(f"  ✓ Compliance record created")
    print(f"    Declared workers: 10")
    print(f"    Status: Compliant (for now)")
    return compliance


def print_demo_summary(org, admin, doctor, org_user, workers):
    """Print summary of the demo setup."""
    print("\n" + "=" * 60)
    print("DEMO SEED COMPLETE")
    print("=" * 60)
    
    print("\n📋 LOGIN CREDENTIALS:")
    print("-" * 40)
    print(f"  Super Admin:        9999999999 / admin123")
    print(f"  District Admin:     9136912135 / admin123  (Krushnali Biradar)")
    print(f"  Doctor:             9700000001 / doctor123 (Dr. Rajesh Menon)")
    print(f"  Org User:           8104030064 / org123    (Manas Nanivadekar)")
    
    print("\n🏢 ORGANISATION:")
    print("-" * 40)
    print(f"  Name:       DreamWorks Limited")
    print(f"  ID:         {org.id}")
    print(f"  Workers:    {len(workers)} (all declared, compliant)")
    
    print("\n📝 DEMO FLOW 1 - CREATE NEW MIGRANT:")
    print("-" * 40)
    print(f"  1. Login as Doctor (9700000001 / doctor123)")
    print(f"  2. POST /migrants to create new migrant")
    print(f"     → UMID will be auto-generated")
    print(f"     → WhatsApp notification sent")
    print(f"  3. POST /consultations for diagnosis")
    print(f"     → If contagious disease detected:")
    print(f"        - Inference engine triggers")
    print(f"        - Admin notified")
    print(f"        - Create geofence for quarantine")
    
    print("\n📝 DEMO FLOW 2 - COMPLIANCE VIOLATION:")
    print("-" * 40)
    print(f"  1. Add more migrants to organisation (via Doctor)")
    print(f"  2. Organisation now has MORE workers than declared (10)")
    print(f"  3. POST /compliance/audit/{org.id}")
    print(f"     → Violations will be detected")
    print(f"     → Admin notified")
    
    print("\n🔗 KEY API ENDPOINTS:")
    print("-" * 40)
    print(f"  POST /migrants                    - Create new migrant (Doctor)")
    print(f"  POST /consultations               - Create consultation")
    print(f"  POST /geofences                   - Create quarantine zone")
    print(f"  POST /locations                   - Submit location (triggers breach check)")
    print(f"  POST /compliance/audit/{org.id}   - Run compliance audit")
    print(f"  GET  /alerts/active               - View active alerts")
    print(f"  GET  /analytics/dashboard         - Dashboard stats")
    
    print("\n" + "=" * 60)
    print("Server running at http://0.0.0.0:8000")
    print("API Docs at http://0.0.0.0:8000/docs")
    print("=" * 60)


def main():
    """Run the demo seed."""
    print("\n" + "=" * 60)
    print("UMID HEALTH SYSTEM - DEMO SEED")
    print("=" * 60 + "\n")
    
    Base.metadata.create_all(bind=engine)
    print("Database tables created.\n")
    
    db = SessionLocal()
    try:
        clear_database(db)
        
        # Setup base data
        districts = seed_districts(db)
        kochi_district = districts["EKM"]
        
        super_admin = seed_super_admin(db)
        krushnali_admin = seed_krushnali_admin(db, kochi_district)
        doctor = seed_doctor(db, kochi_district)
        org, org_user = seed_dreamworks_organisation(db, kochi_district)
        
        # Create existing workers (10 - matching declared count)
        workers = seed_existing_workers(db, org, kochi_district, doctor, count=10)
        
        # Setup compliance (initially compliant)
        compliance = setup_compliance_record(db, org)
        
        # Print demo instructions
        print_demo_summary(org, krushnali_admin, doctor, org_user, workers)
        
    finally:
        db.close()


if __name__ == "__main__":
    main()
