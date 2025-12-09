"""Seed script to create initial data for the UMID Health system - Kerala State."""

import sys
import os
import random
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine, Base
from app.models.district import District
from app.models.user import User, UserRole
from app.models.organisation import Organisation
from app.models.migrant import Migrant, Gender, MigrantStatus
from app.models.doctor_profile import DoctorProfile
from app.models.consultation import Consultation
from app.models.geofence import Geofence
from app.models.location_log import LocationLog
from app.models.alert import Alert, AlertStatus
from app.services.auth import hash_password
from app.services.umid import generate_umid
from app.models.compliance import OrganisationCompliance, ComplianceViolation, ViolationSeverity, ViolationStatus, ComplianceCategory
from app.services.compliance import run_compliance_audit


# Kerala districts with approximate coordinates
KERALA_DISTRICTS = [
    ("Thiruvananthapuram", "TVM", 8.5241, 76.9366),
    ("Kollam", "KLM", 8.8932, 76.6141),
    ("Pathanamthitta", "PTA", 9.2648, 76.7870),
    ("Alappuzha", "ALP", 9.4981, 76.3388),
    ("Kottayam", "KTM", 9.5916, 76.5222),
    ("Idukki", "IDK", 9.9189, 77.1025),
    ("Ernakulam", "EKM", 9.9816, 76.2999),
    ("Thrissur", "TSR", 10.5276, 76.2144),
    ("Palakkad", "PKD", 10.7867, 76.6548),
    ("Malappuram", "MLP", 11.0510, 76.0711),
    ("Kozhikode", "KZH", 11.2588, 75.7804),
    ("Wayanad", "WYD", 11.6854, 76.1320),
    ("Kannur", "KNR", 11.8745, 75.3704),
    ("Kasaragod", "KSD", 12.4996, 74.9869),
]

# Contagious diseases for Kerala context
CONTAGIOUS_DISEASES = [
    "Dengue Fever",
    "Chikungunya",
    "Leptospirosis",
    "Tuberculosis",
    "Hepatitis A",
    "Hepatitis B",
    "COVID-19",
    "Typhoid",
    "Malaria",
    "Nipah Virus",
    "H1N1 Influenza",
    "Cholera",
]

# Sample organisation names
ORGANISATION_NAMES = [
    "Kerala Construction Corp",
    "Malabar Textiles Ltd",
    "Cochin Shipyard Contractors",
    "Kerala Agro Industries",
    "Trivandrum Metro Project",
    "Kochi Smart City Works",
    "Calicut Fisheries Co-op",
    "Palakkad Rice Mills",
    "Thrissur Gold Works",
    "Kannur Handloom Society",
    "Kollam Cashew Processing",
    "Wayanad Tea Estates",
    "Idukki Spice Plantations",
    "Alappuzha Coir Industries",
]

# Sample migrant names (common North Indian names)
MIGRANT_FIRST_NAMES = [
    "Ramesh", "Suresh", "Mukesh", "Rajesh", "Dinesh",
    "Anil", "Sunil", "Manoj", "Vinod", "Pramod",
    "Sanjay", "Vijay", "Ajay", "Ravi", "Kumar",
    "Deepak", "Ashok", "Rakesh", "Naresh", "Ganesh",
    "Lakshmi", "Sunita", "Anita", "Geeta", "Seema",
    "Kamla", "Radha", "Sita", "Meena", "Reena",
]

MIGRANT_LAST_NAMES = [
    "Yadav", "Singh", "Kumar", "Sharma", "Verma",
    "Gupta", "Jha", "Mishra", "Pandey", "Tiwari",
    "Patel", "Shah", "Das", "Roy", "Mandal",
    "Prasad", "Sahu", "Mahto", "Ram", "Paswan",
]

# Doctor names
DOCTOR_NAMES = [
    ("Dr. Arun Menon", "Cardiology"),
    ("Dr. Priya Nair", "General Medicine"),
    ("Dr. Suresh Pillai", "Pulmonology"),
    ("Dr. Lakshmi Iyer", "Infectious Disease"),
    ("Dr. Rajesh Varma", "General Medicine"),
    ("Dr. Deepa Krishna", "Pediatrics"),
    ("Dr. Mohan Das", "General Medicine"),
    ("Dr. Anitha Kumari", "Dermatology"),
    ("Dr. Vijay Kumar", "Orthopedics"),
    ("Dr. Shanti Devi", "Gynecology"),
]


def seed_districts(db):
    """Seed Kerala districts."""
    print("Seeding districts...")
    districts = {}
    
    for name, code, lat, lng in KERALA_DISTRICTS:
        existing = db.query(District).filter(District.code == code).first()
        if not existing:
            district = District(name=name, code=code, state="Kerala")
            db.add(district)
            db.flush()
            districts[code] = district
            print(f"  Created district: {name} ({code})")
        else:
            districts[code] = existing
            print(f"  District already exists: {name} ({code})")
    
    db.commit()
    print("Districts seeded.\n")
    return districts


def seed_super_admin(db):
    """Seed default super admin user."""
    print("Seeding super admin...")
    
    phone = "9999999999"
    existing = db.query(User).filter(User.phone == phone).first()
    
    if not existing:
        admin = User(
            name="Kerala State Health Admin",
            phone=phone,
            password_hash=hash_password("admin123"),
            role=UserRole.SUPER_ADMIN,
        )
        db.add(admin)
        db.commit()
        print(f"  Created super admin: {phone} / admin123")
        return admin
    else:
        print(f"  Super admin already exists: {phone}")
        return existing


def seed_district_admins(db, districts):
    """Seed district admins for each district."""
    print("Seeding district admins...")
    admins = {}
    
    for i, (code, district) in enumerate(districts.items()):
        phone = f"88888880{i:02d}"
        existing = db.query(User).filter(User.phone == phone).first()
        
        if not existing:
            admin = User(
                name=f"{district.name} District Admin",
                phone=phone,
                password_hash=hash_password("admin123"),
                role=UserRole.ADMIN,
                district_id=district.id,
            )
            db.add(admin)
            db.flush()
            admins[code] = admin
            print(f"  Created admin for {district.name}: {phone}")
        else:
            admins[code] = existing
            print(f"  Admin already exists for {district.name}")
    
    db.commit()
    print("District admins seeded.\n")
    return admins


def seed_organisations(db, districts):
    """Seed sample organisations across districts."""
    print("Seeding organisations...")
    organisations = []
    
    district_list = list(districts.values())
    
    for i, org_name in enumerate(ORGANISATION_NAMES):
        existing = db.query(Organisation).filter(Organisation.name == org_name).first()
        
        if not existing:
            district = district_list[i % len(district_list)]
            org = Organisation(
                name=org_name,
                registration_no=f"KL{district.code}{random.randint(1000, 9999)}",
                contact_person=f"Manager {i+1}",
                contact_phone=f"94460{random.randint(10000, 99999)}",
                contact_email=f"contact@{org_name.lower().replace(' ', '')[:10]}.com",
                address=f"Industrial Area, {district.name}, Kerala",
                district_id=district.id,
            )
            db.add(org)
            db.flush()
            organisations.append(org)
            print(f"  Created organisation: {org_name} in {district.name}")
        else:
            organisations.append(existing)
    
    db.commit()
    print("Organisations seeded.\n")
    return organisations


def seed_doctors(db, districts):
    """Seed doctors across districts."""
    print("Seeding doctors...")
    doctors = []
    
    district_list = list(districts.values())
    
    for i, (name, specialization) in enumerate(DOCTOR_NAMES):
        phone = f"97000{i:05d}"
        existing = db.query(User).filter(User.phone == phone).first()
        
        if not existing:
            district = district_list[i % len(district_list)]
            
            # Create user
            user = User(
                name=name,
                phone=phone,
                password_hash=hash_password("doctor123"),
                role=UserRole.DOCTOR,
                district_id=district.id,
            )
            db.add(user)
            db.flush()
            
            # Create doctor profile
            profile = DoctorProfile(
                user_id=user.id,
                registration_no=f"KMC{random.randint(10000, 99999)}",
                specialization=specialization,
                qualification="MBBS, MD",
                hospital_name=f"{district.name} District Hospital",
            )
            db.add(profile)
            doctors.append(user)
            print(f"  Created doctor: {name} ({specialization}) in {district.name}")
        else:
            doctors.append(existing)
    
    db.commit()
    print("Doctors seeded.\n")
    return doctors


def seed_migrants(db, districts, organisations, doctors):
    """Seed migrant workers with UMID."""
    print("Seeding migrants...")
    migrants = []
    
    district_list = list(districts.values())
    num_migrants = 100  # Create 100 migrants
    
    for i in range(num_migrants):
        phone = f"91{random.randint(10000000, 99999999)}"
        existing = db.query(Migrant).filter(Migrant.phone == phone).first()
        
        if existing:
            migrants.append(existing)
            continue
        
        first_name = random.choice(MIGRANT_FIRST_NAMES)
        last_name = random.choice(MIGRANT_LAST_NAMES)
        gender = Gender.MALE if first_name in MIGRANT_FIRST_NAMES[:20] else Gender.FEMALE
        
        district = random.choice(district_list)
        org = random.choice(organisations) if random.random() > 0.2 else None  # 80% have org
        doctor = random.choice(doctors)
        
        # Generate UMID
        umid = generate_umid(db)
        
        # Some migrants have diseases
        has_disease = random.random() < 0.15  # 15% have diseases
        current_diseases = []
        is_quarantined = False
        
        if has_disease:
            num_diseases = random.randint(1, 2)
            current_diseases = random.sample(CONTAGIOUS_DISEASES, num_diseases)
            is_quarantined = random.random() < 0.6  # 60% of sick are quarantined
        
        migrant = Migrant(
            umid=umid,
            name=f"{first_name} {last_name}",
            age=random.randint(18, 55),
            gender=gender,
            phone=phone,
            aadhar_id=f"{random.randint(100000000000, 999999999999)}" if random.random() > 0.3 else None,
            abha_id=f"ABHA{random.randint(10000000, 99999999)}" if random.random() > 0.5 else None,
            medical_history={
                "blood_group": random.choice(["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"]),
                "allergies": random.choice([[], ["Penicillin"], ["Dust"], ["Pollen"]]),
                "chronic_conditions": random.choice([[], ["Diabetes"], ["Hypertension"], []]),
            },
            current_diseases=current_diseases,
            is_quarantined=is_quarantined,
            status=MigrantStatus.ACTIVE,
            district_id=district.id,
            organisation_id=org.id if org else None,
            created_by=doctor.id,
        )
        
        db.add(migrant)
        db.flush()
        migrants.append(migrant)
        
        if (i + 1) % 20 == 0:
            print(f"  Created {i + 1} migrants...")
    
    db.commit()
    print(f"Created {len(migrants)} migrants.\n")
    return migrants


def seed_consultations(db, migrants, doctors):
    """Seed consultation records."""
    print("Seeding consultations...")
    consultations = []
    
    # Create consultations for migrants with diseases
    sick_migrants = [m for m in migrants if m.current_diseases]
    
    for migrant in sick_migrants:
        doctor = random.choice(doctors)
        
        consultation = Consultation(
            migrant_id=migrant.id,
            doctor_id=doctor.id,
            consultation_type=random.choice(["in_person", "video_call"]),
            scheduled_at=datetime.utcnow() - timedelta(days=random.randint(1, 30)),
            conducted_at=datetime.utcnow() - timedelta(days=random.randint(0, 29)),
            symptoms=f"Patient presents with symptoms of {', '.join(migrant.current_diseases)}",
            diagnosis=migrant.current_diseases[0] if migrant.current_diseases else "Under observation",
            prescription=[
                {
                    "medicine_name": "Paracetamol 500mg",
                    "dosage": "1 tablet",
                    "frequency": "3 times daily",
                    "duration": "5 days",
                    "notes": "After food"
                },
                {
                    "medicine_name": "ORS",
                    "dosage": "1 sachet",
                    "frequency": "2 times daily",
                    "duration": "3 days",
                    "notes": "Mix with 1L water"
                }
            ],
            notes="Patient advised rest and isolation. Follow-up required.",
            follow_up_date=datetime.utcnow() + timedelta(days=7),
        )
        db.add(consultation)
        consultations.append(consultation)
    
    # Add some routine checkups for healthy migrants
    healthy_migrants = random.sample([m for m in migrants if not m.current_diseases], min(30, len(migrants)))
    
    for migrant in healthy_migrants:
        doctor = random.choice(doctors)
        
        consultation = Consultation(
            migrant_id=migrant.id,
            doctor_id=doctor.id,
            consultation_type="in_person",
            scheduled_at=datetime.utcnow() - timedelta(days=random.randint(1, 60)),
            conducted_at=datetime.utcnow() - timedelta(days=random.randint(0, 59)),
            symptoms="Routine health checkup",
            diagnosis="No significant findings",
            prescription=[],
            notes="Patient in good health. Advised regular exercise and balanced diet.",
        )
        db.add(consultation)
        consultations.append(consultation)
    
    db.commit()
    print(f"Created {len(consultations)} consultations.\n")
    return consultations


def seed_geofences(db, migrants, districts):
    """Seed geofences for quarantined migrants."""
    print("Seeding geofences...")
    geofences = []
    
    quarantined = [m for m in migrants if m.is_quarantined]
    district_coords = {code: (lat, lng) for name, code, lat, lng in KERALA_DISTRICTS}
    
    # Get admin for creating geofences
    admin = db.query(User).filter(User.role == UserRole.SUPER_ADMIN).first()
    
    for migrant in quarantined:
        district = db.query(District).filter(District.id == migrant.district_id).first()
        coords = district_coords.get(district.code, (10.0, 76.0))
        
        # Add some randomness to coordinates
        lat = coords[0] + random.uniform(-0.05, 0.05)
        lng = coords[1] + random.uniform(-0.05, 0.05)
        
        geofence = Geofence(
            migrant_id=migrant.id,
            center_lat=lat,
            center_lng=lng,
            radius_meters=random.choice([500, 1000, 2000]),
            is_active=True,
            reason=f"Quarantine due to {migrant.current_diseases[0] if migrant.current_diseases else 'disease'}",
            disease_name=migrant.current_diseases[0] if migrant.current_diseases else None,
            valid_from=datetime.utcnow() - timedelta(days=random.randint(1, 14)),
            valid_until=datetime.utcnow() + timedelta(days=random.randint(7, 21)),
            created_by=admin.id,
        )
        db.add(geofence)
        geofences.append(geofence)
    
    db.commit()
    print(f"Created {len(geofences)} geofences.\n")
    return geofences


def seed_location_logs(db, migrants, districts):
    """Seed location logs for migrants."""
    print("Seeding location logs...")
    
    district_coords = {code: (lat, lng) for name, code, lat, lng in KERALA_DISTRICTS}
    logs_created = 0
    
    # Create location logs for a subset of migrants
    sample_migrants = random.sample(migrants, min(50, len(migrants)))
    
    for migrant in sample_migrants:
        district = db.query(District).filter(District.id == migrant.district_id).first()
        base_coords = district_coords.get(district.code, (10.0, 76.0))
        
        # Create 5-10 location logs per migrant over past week
        num_logs = random.randint(5, 10)
        
        for j in range(num_logs):
            lat = base_coords[0] + random.uniform(-0.02, 0.02)
            lng = base_coords[1] + random.uniform(-0.02, 0.02)
            
            log = LocationLog(
                migrant_id=migrant.id,
                latitude=lat,
                longitude=lng,
                accuracy_meters=random.uniform(5, 50),
                source="mobile_app",
                device_id=f"device_{migrant.id}_{random.randint(1000, 9999)}",
                captured_at=datetime.utcnow() - timedelta(
                    days=random.randint(0, 7),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59)
                ),
            )
            db.add(log)
            logs_created += 1
    
    db.commit()
    print(f"Created {logs_created} location logs.\n")


def seed_alerts(db, migrants, geofences):
    """Seed some geofence breach alerts."""
    print("Seeding alerts...")
    alerts = []
    
    # Create alerts for some quarantined migrants
    quarantined = [m for m in migrants if m.is_quarantined]
    
    for migrant in random.sample(quarantined, min(5, len(quarantined))):
        geofence = next((g for g in geofences if g.migrant_id == migrant.id), None)
        
        if geofence:
            # Breach location (outside geofence)
            breach_lat = geofence.center_lat + random.uniform(0.02, 0.05)
            breach_lng = geofence.center_lng + random.uniform(0.02, 0.05)
            
            alert = Alert(
                migrant_id=migrant.id,
                geofence_id=geofence.id,
                alert_type="geofence_breach",
                status=random.choice([AlertStatus.ACTIVE, AlertStatus.ACKNOWLEDGED]),
                message=f"Migrant breached quarantine geofence. Distance: {random.randint(100, 500)}m from boundary.",
                breach_lat=breach_lat,
                breach_lng=breach_lng,
                distance_from_fence=random.uniform(100, 500),
                triggered_at=datetime.utcnow() - timedelta(hours=random.randint(1, 48)),
            )
            db.add(alert)
            alerts.append(alert)
    
    db.commit()
    print(f"Created {len(alerts)} alerts.\n")
    return alerts


def seed_org_users(db, organisations):
    """Seed organisation users."""
    print("Seeding organisation users...")
    
    for i, org in enumerate(organisations[:5]):  # First 5 orgs get users
        phone = f"96000{i:05d}"
        existing = db.query(User).filter(User.phone == phone).first()
        
        if not existing:
            user = User(
                name=f"{org.name} Manager",
                phone=phone,
                password_hash=hash_password("org123"),
                role=UserRole.ORG_USER,
                district_id=org.district_id,
                organisation_id=org.id,
            )
            db.add(user)
            print(f"  Created org user for {org.name}: {phone}")
    
    db.commit()
    print("Organisation users seeded.\n")


def seed_compliance_data(db, organisations):
    """Seed compliance records with intentional violations for demo."""
    print("Seeding compliance data...")
    
    compliance_records = []
    total_violations = 0
    
    for i, org in enumerate(organisations):
        # Get actual worker count
        worker_count = db.query(Migrant).filter(
            Migrant.organisation_id == org.id,
            Migrant.status == MigrantStatus.ACTIVE
        ).count()
        
        # Create compliance record with varying levels of compliance
        # Some orgs will be compliant, others will have violations
        compliance_level = random.choice(["good", "partial", "poor", "very_poor"])
        
        if compliance_level == "good":
            declared = worker_count
            passbooks = worker_count
            fee_paid = 300.0
            deposit = worker_count * 20
            has_medical = True
            has_canteen = worker_count >= 100
            has_rest = True
            has_creche = True
            has_accommodation = True
            annual_return = True
        elif compliance_level == "partial":
            declared = worker_count + random.randint(0, 5)
            passbooks = max(0, worker_count - random.randint(2, 5))
            fee_paid = 150.0
            deposit = worker_count * 10
            has_medical = True
            has_canteen = False
            has_rest = True
            has_creche = False
            has_accommodation = True
            annual_return = random.choice([True, False])
        elif compliance_level == "poor":
            declared = worker_count + random.randint(5, 15)  # Underdeclaring
            passbooks = max(0, worker_count - random.randint(5, 10))
            fee_paid = 60.0
            deposit = 0
            has_medical = False
            has_canteen = False
            has_rest = False
            has_creche = False
            has_accommodation = False
            annual_return = False
        else:  # very_poor
            declared = worker_count + random.randint(10, 20)  # Major underdeclaring
            passbooks = random.randint(0, 3)
            fee_paid = 0
            deposit = 0
            has_medical = False
            has_canteen = False
            has_rest = False
            has_creche = False
            has_accommodation = False
            annual_return = False
        
        compliance = OrganisationCompliance(
            organisation_id=org.id,
            declared_worker_count=declared,
            registered_worker_count=worker_count,
            registration_number=f"REG-{org.district_id}-{random.randint(1000, 9999)}",
            registration_date=datetime.utcnow() - timedelta(days=random.randint(30, 365)),
            registration_valid_until=datetime.utcnow() + timedelta(days=random.randint(-30, 365)),
            registration_fee_paid=fee_paid,
            license_number=f"LIC-{random.randint(10000, 99999)}",
            license_valid_until=datetime.utcnow() + timedelta(days=random.randint(-60, 300)),
            security_deposit_amount=float(deposit),
            has_medical_facilities=has_medical,
            has_canteen=has_canteen,
            has_rest_rooms=has_rest,
            has_creche=has_creche,
            has_residential_accommodation=has_accommodation,
            passbooks_issued=passbooks,
            annual_return_submitted=annual_return,
            annual_return_date=datetime.utcnow() - timedelta(days=60) if annual_return else None,
        )
        
        db.add(compliance)
        db.flush()
        compliance_records.append(compliance)
        
        print(f"  Created compliance record for {org.name} ({compliance_level})")
    
    db.commit()
    
    # Now run audits to generate violations
    print("\nRunning compliance audits...")
    for compliance in compliance_records:
        try:
            _, violations = run_compliance_audit(db, compliance.organisation_id)
            total_violations += len(violations)
        except Exception as e:
            print(f"  Warning: Audit failed for org {compliance.organisation_id}: {e}")
    
    print(f"\nCompliance data seeded. Total violations detected: {total_violations}\n")
    return compliance_records


def main():
    """Run all seed functions."""
    print("=" * 60)
    print("UMID Health System - Kerala State Database Seeding")
    print("=" * 60 + "\n")
    
    # Create tables
    Base.metadata.create_all(bind=engine)
    print("Tables created/verified.\n")
    
    db = SessionLocal()
    try:
        # Seed in order of dependencies
        districts = seed_districts(db)
        super_admin = seed_super_admin(db)
        district_admins = seed_district_admins(db, districts)
        organisations = seed_organisations(db, districts)
        seed_org_users(db, organisations)
        doctors = seed_doctors(db, districts)
        migrants = seed_migrants(db, districts, organisations, doctors)
        consultations = seed_consultations(db, migrants, doctors)
        geofences = seed_geofences(db, migrants, districts)
        seed_location_logs(db, migrants, districts)
        alerts = seed_alerts(db, migrants, geofences)
        compliance_records = seed_compliance_data(db, organisations)
        
        # Print summary
        print("=" * 60)
        print("SEEDING COMPLETE - SUMMARY")
        print("=" * 60)
        print(f"\n  Districts:        14 (All Kerala districts)")
        print(f"  Super Admin:      1")
        print(f"  District Admins:  {len(district_admins)}")
        print(f"  Organisations:    {len(organisations)}")
        print(f"  Doctors:          {len(doctors)}")
        print(f"  Migrants:         {len(migrants)}")
        print(f"  - With diseases:  {len([m for m in migrants if m.current_diseases])}")
        print(f"  - Quarantined:    {len([m for m in migrants if m.is_quarantined])}")
        print(f"  Consultations:    {len(consultations)}")
        print(f"  Geofences:        {len(geofences)}")
        print(f"  Active Alerts:    {len(alerts)}")
        print(f"  Compliance Recs:  {len(compliance_records)}")
        
        # Count violations
        from app.models.compliance import ComplianceViolation, ViolationStatus
        active_violations = db.query(ComplianceViolation).filter(
            ComplianceViolation.status == ViolationStatus.ACTIVE
        ).count()
        print(f"  Active Violations: {active_violations}")
        
        print("\n" + "=" * 60)
        print("DEFAULT CREDENTIALS")
        print("=" * 60)
        print("\n  Super Admin:      9999999999 / admin123")
        print("  District Admins:  8888888000-13 / admin123")
        print("  Doctors:          9700000000-09 / doctor123")
        print("  Org Users:        9600000000-04 / org123")
        
        print("\n" + "=" * 60)
        print("CONTAGIOUS DISEASES IN SYSTEM")
        print("=" * 60)
        for disease in CONTAGIOUS_DISEASES:
            count = len([m for m in migrants if disease in (m.current_diseases or [])])
            if count > 0:
                print(f"  {disease}: {count} cases")
        
    finally:
        db.close()


if __name__ == "__main__":
    main()
