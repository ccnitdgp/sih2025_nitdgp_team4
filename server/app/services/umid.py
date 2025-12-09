"""UMID Generator Service - generates unique migrant health IDs."""

import random
import string
from sqlalchemy.orm import Session
from app.models.migrant import Migrant


def generate_umid_segment() -> str:
    """Generate a 4-digit segment."""
    return ''.join(random.choices(string.digits, k=4))


def generate_umid(db: Session) -> str:
    """
    Generate a unique UMID in format UMID-####-####-####
    Ensures uniqueness by checking against existing records.
    """
    max_attempts = 100
    
    for _ in range(max_attempts):
        umid = f"UMID-{generate_umid_segment()}-{generate_umid_segment()}-{generate_umid_segment()}"
        
        # Check if UMID already exists
        existing = db.query(Migrant).filter(Migrant.umid == umid).first()
        if not existing:
            return umid
    
    # Fallback: add timestamp suffix (should rarely happen)
    import time
    timestamp = str(int(time.time()))[-4:]
    return f"UMID-{generate_umid_segment()}-{generate_umid_segment()}-{timestamp}"


def is_valid_umid(umid: str) -> bool:
    """Validate UMID format."""
    if not umid:
        return False
    
    parts = umid.split("-")
    if len(parts) != 4:
        return False
    
    if parts[0] != "UMID":
        return False
    
    for segment in parts[1:]:
        if len(segment) != 4 or not segment.isdigit():
            return False
    
    return True

