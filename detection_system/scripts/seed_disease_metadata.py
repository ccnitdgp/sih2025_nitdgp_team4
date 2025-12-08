"""
Seed Disease Metadata
Populates CFR, R0, seasonal patterns, and other metadata for key epidemic diseases

Data sources:
- WHO Disease Outbreak News
- CDC Yellow Book
- INFORM Epidemic Risk Index
- PubMed systematic reviews
"""

import os
import sys
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.database import get_db_client


# Disease metadata based on WHO, CDC, and research
DISEASE_METADATA = {
    "1A00": {  # Cholera
        "cfr": 0.01,
        "r0_min": 1.1,
        "r0_max": 2.5,
        "incubation_days_min": 1,
        "incubation_days_max": 5,
        "transmissibility": 0.6,
        "seasonal_months": [6, 7, 8, 9],  # Monsoon season
        "endemic_regions": ["South Asia", "Africa", "India", "Bangladesh", "Nigeria", "Haiti"]
    },
    "1D20": {  # Dengue
        "cfr": 0.01,
        "r0_min": 1.5,
        "r0_max": 3.0,
        "incubation_days_min": 4,
        "incubation_days_max": 10,
        "transmissibility": 0.7,
        "seasonal_months": [7, 8, 9, 10],  # Monsoon/rainy season
        "endemic_regions": ["Southeast Asia", "South Asia", "Central America", "South America", "Thailand", "Vietnam", "India", "Brazil"]
    },
    "1C62.1": {  # Malaria
        "cfr": 0.002,
        "r0_min": 1.5,
        "r0_max": 100.0,  # Highly variable
        "incubation_days_min": 7,
        "incubation_days_max": 30,
        "transmissibility": 0.8,
        "seasonal_months": [6, 7, 8, 9, 10],  # Rainy season
        "endemic_regions": ["Sub-Saharan Africa", "South Asia", "Southeast Asia", "Africa", "India"]
    },
    "1A07": {  # Typhoid fever
        "cfr": 0.01,
        "r0_min": 3.0,
        "r0_max": 5.0,
        "incubation_days_min": 6,
        "incubation_days_max": 30,
        "transmissibility": 0.65,
        "seasonal_months": [5, 6, 7, 8, 9],  # Summer/monsoon
        "endemic_regions": ["South Asia", "Africa", "India", "Pakistan", "Bangladesh"]
    },
    "1B10": {  # Tuberculosis
        "cfr": 0.15,
        "r0_min": 0.3,
        "r0_max": 4.0,
        "incubation_days_min": 14,
        "incubation_days_max": 90,
        "transmissibility": 0.5,
        "seasonal_months": [],  # Year-round
        "endemic_regions": ["South Asia", "Southeast Asia", "Africa", "India", "China"]
    },
    "RA01": {  # COVID-19
        "cfr": 0.02,
        "r0_min": 2.0,
        "r0_max": 5.7,
        "incubation_days_min": 2,
        "incubation_days_max": 14,
        "transmissibility": 0.85,
        "seasonal_months": [11, 12, 1, 2, 3],  # Winter
        "endemic_regions": ["Global"]
    },
    "1E90": {  # Ebola
        "cfr": 0.50,
        "r0_min": 1.5,
        "r0_max": 2.5,
        "incubation_days_min": 2,
        "incubation_days_max": 21,
        "transmissibility": 0.4,
        "seasonal_months": [],  # Not seasonal
        "endemic_regions": ["West Africa", "Central Africa", "Guinea", "Sierra Leone", "Liberia"]
    },
    "1D23": {  # Zika virus
        "cfr": 0.001,
        "r0_min": 1.5,
        "r0_max": 6.6,
        "incubation_days_min": 3,
        "incubation_days_max": 14,
        "transmissibility": 0.6,
        "seasonal_months": [5, 6, 7, 8, 9],  # Warm season
        "endemic_regions": ["Americas", "Southeast Asia", "Pacific Islands", "Brazil"]
    },
    "1D24": {  # Chikungunya
        "cfr": 0.001,
        "r0_min": 2.0,
        "r0_max": 5.0,
        "incubation_days_min": 3,
        "incubation_days_max": 7,
        "transmissibility": 0.7,
        "seasonal_months": [6, 7, 8, 9, 10],  # Monsoon
        "endemic_regions": ["Africa", "Asia", "Americas", "India", "Thailand"]
    },
    "1D40": {  # Yellow fever
        "cfr": 0.15,
        "r0_min": 3.0,
        "r0_max": 6.0,
        "incubation_days_min": 3,
        "incubation_days_max": 6,
        "transmissibility": 0.7,
        "seasonal_months": [1, 2, 3, 4, 5],  # Dry season
        "endemic_regions": ["Sub-Saharan Africa", "South America", "Brazil", "Nigeria"]
    },
    "1B52": {  # Measles
        "cfr": 0.002,
        "r0_min": 12.0,
        "r0_max": 18.0,
        "incubation_days_min": 7,
        "incubation_days_max": 21,
        "transmissibility": 0.95,
        "seasonal_months": [12, 1, 2, 3, 4],  # Winter/spring
        "endemic_regions": ["Global"]
    },
    "1C30": {  # Influenza
        "cfr": 0.001,
        "r0_min": 1.3,
        "r0_max": 1.8,
        "incubation_days_min": 1,
        "incubation_days_max": 4,
        "transmissibility": 0.75,
        "seasonal_months": [11, 12, 1, 2, 3],  # Winter
        "endemic_regions": ["Global"]
    },
    "1A02": {  # Shigellosis
        "cfr": 0.005,
        "r0_min": 1.2,
        "r0_max": 3.0,
        "incubation_days_min": 1,
        "incubation_days_max": 7,
        "transmissibility": 0.6,
        "seasonal_months": [6, 7, 8, 9],  # Summer/monsoon
        "endemic_regions": ["South Asia", "Africa"]
    },
    "1A40": {  # Gastroenteritis (unspecified)
        "cfr": 0.001,
        "r0_min": 1.0,
        "r0_max": 2.0,
        "incubation_days_min": 1,
        "incubation_days_max": 5,
        "transmissibility": 0.5,
        "seasonal_months": [],  # Year-round
        "endemic_regions": ["Global"]
    },
    "1A1Z": {  # Food poisoning (bacterial foodborne, unspecified)
        "cfr": 0.001,
        "r0_min": 1.0,
        "r0_max": 1.5,
        "incubation_days_min": 1,
        "incubation_days_max": 3,
        "transmissibility": 0.3,
        "seasonal_months": [5, 6, 7, 8],  # Summer
        "endemic_regions": ["Global"]
    }
}


def seed_metadata(dry_run: bool = False):
    """
    Seed disease metadata into Supabase
    
    Args:
        dry_run: If True, just print what would be updated without saving
    """
    print("=" * 60)
    print("Disease Metadata Seeding")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Mode: {'DRY RUN (no changes)' if dry_run else 'LIVE (will update database)'}")
    print()
    
    if not dry_run:
        try:
            db = get_db_client()
            print("✓ Connected to database")
        except Exception as e:
            print(f"❌ Cannot connect to database: {e}")
            print("Make sure SUPABASE_URL and SUPABASE_KEY are set in .env")
            return
    
    print(f"\nProcessing {len(DISEASE_METADATA)} diseases...")
    print("-" * 60)
    
    updated_count = 0
    not_found_count = 0
    
    for icd_code, metadata in DISEASE_METADATA.items():
        print(f"\n{icd_code}:")
        
        if dry_run:
            print(f"  Would update with:")
            print(f"    CFR: {metadata['cfr']}")
            print(f"    R0: {metadata['r0_min']} - {metadata['r0_max']}")
            print(f"    Incubation: {metadata['incubation_days_min']}-{metadata['incubation_days_max']} days")
            print(f"    Transmissibility: {metadata['transmissibility']}")
            print(f"    Seasonal months: {metadata['seasonal_months']}")
            print(f"    Endemic regions: {metadata['endemic_regions']}")
            updated_count += 1
        else:
            try:
                # Check if disease exists
                response = db.client.table("diseases").select("id, title").eq("icd_code", icd_code).execute()
                
                if not response.data:
                    print(f"  ⚠ Disease not found in database")
                    not_found_count += 1
                    continue
                
                disease = response.data[0]
                print(f"  Found: {disease['title'][:50]}")
                
                # Update metadata
                update_data = {
                    **metadata,
                    "metadata_updated_at": datetime.now().isoformat()
                }
                
                db.client.table("diseases").update(update_data).eq("icd_code", icd_code).execute()
                
                print(f"  ✓ Updated successfully")
                updated_count += 1
                
            except Exception as e:
                print(f"  ❌ Error: {e}")
    
    print()
    print("=" * 60)
    print("Seeding Complete")
    print("=" * 60)
    print(f"Updated: {updated_count}")
    print(f"Not found: {not_found_count}")
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Seed disease metadata')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without making changes')
    args = parser.parse_args()
    
    seed_metadata(dry_run=args.dry_run)
