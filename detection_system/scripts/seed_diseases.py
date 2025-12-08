"""
Seed Diseases Script
Parses ICD-11 XLSX data and seeds it to Supabase

Usage:
    python scripts/seed_diseases.py [--convert-only] [--seed-only]

Options:
    --convert-only  Only convert XLSX to CSV, don't seed to database
    --seed-only     Only seed from existing CSV, don't convert XLSX
"""

import os
import sys
import re
import argparse
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from config import ICD11_XLSX_PATH, ICD11_CSV_PATH


def convert_xlsx_to_csv(xlsx_path: str, csv_path: str) -> pd.DataFrame:
    """
    Convert ICD-11 XLSX file to CSV format
    
    Args:
        xlsx_path: Path to the XLSX file
        csv_path: Path to save the CSV file
        
    Returns:
        DataFrame with the converted data
    """
    print(f"Reading XLSX file: {xlsx_path}")
    
    # Read the XLSX file
    df = pd.read_excel(xlsx_path, engine='openpyxl')
    
    print(f"Loaded {len(df)} rows from XLSX")
    print(f"Columns: {list(df.columns)}")
    
    # Rename columns to match our schema (handle various column name formats)
    column_mapping = {
        'Foundation URI': 'foundation_uri',
        'FoundationURI': 'foundation_uri',
        'Linearization (release) URI': 'linearization_uri',
        'LinearizationURI': 'linearization_uri',
        'Linearization URI': 'linearization_uri',
        'Code': 'icd_code',
        'BlockId': 'block_id',
        'Title': 'title',
        'ClassKind': 'class_kind',
        'DepthInKind': 'depth_in_kind',
        'IsResidual': 'is_residual',
        'PrimaryLocation': 'primary_location',
        'ChapterNo': 'chapter_no',
        'BrowserLink': 'browser_link',
        'isLeaf': 'is_leaf',
        'noOfNonResidualChildren': 'non_residual_children',
        'Primary tabulation': 'primary_tabulation',
        'Grouping1': 'grouping1',
        'Grouping2': 'grouping2',
        'Grouping3': 'grouping3',
        'Grouping4': 'grouping4',
        'Grouping5': 'grouping5',
    }
    
    # Rename columns that exist
    df = df.rename(columns={k: v for k, v in column_mapping.items() if k in df.columns})
    
    # Save to CSV
    df.to_csv(csv_path, index=False)
    print(f"Saved CSV file: {csv_path}")
    
    return df


def clean_title(title: str) -> str:
    """
    Clean disease title for better matching
    - Remove leading dashes and spaces
    - Convert to lowercase
    - Remove special characters
    """
    if not title or pd.isna(title):
        return ""
    
    # Remove leading dashes and spaces
    cleaned = re.sub(r'^[-\s]+', '', str(title))
    # Remove quotes
    cleaned = cleaned.strip('"').strip("'")
    # Convert to lowercase
    cleaned = cleaned.lower()
    # Remove extra whitespace
    cleaned = ' '.join(cleaned.split())
    
    return cleaned


def is_epidemic_disease(row: pd.Series) -> bool:
    """
    Determine if a disease should be marked as epidemic-prone
    
    Chapter 01 (Certain infectious or parasitic diseases) contains
    the primary epidemic-prone diseases
    """
    chapter = str(row.get('chapter_no', '')).strip()
    
    # Chapter 01 is "Certain infectious or parasitic diseases"
    if chapter == '01':
        return True
    
    # Also check for respiratory infections (commonly epidemic)
    if chapter == '12':  # Diseases of the respiratory system
        return True
    
    return False


def prepare_diseases_for_seeding(df: pd.DataFrame) -> list:
    """
    Prepare disease records for insertion into Supabase
    
    Args:
        df: DataFrame with ICD-11 data
        
    Returns:
        List of disease dictionaries ready for insertion
    """
    diseases = []
    
    for _, row in df.iterrows():
        title = row.get('title', row.get('Title', ''))
        if not title or pd.isna(title):
            continue
            
        disease = {
            'icd_code': row.get('icd_code', row.get('Code', None)),
            'foundation_uri': row.get('foundation_uri', row.get('Foundation URI', None)),
            'title': str(title).strip('"').strip(),
            'title_clean': clean_title(title),
            'chapter_no': str(row.get('chapter_no', row.get('ChapterNo', ''))).strip() if pd.notna(row.get('chapter_no', row.get('ChapterNo', ''))) else None,
            'class_kind': row.get('class_kind', row.get('ClassKind', None)),
            'is_leaf': bool(row.get('is_leaf', row.get('isLeaf', False))) if pd.notna(row.get('is_leaf', row.get('isLeaf', False))) else False,
            'is_epidemic': is_epidemic_disease(row),
            'risk_score': 0.0,
            'last_signal_at': None
        }
        
        # Clean up None values for text fields
        if pd.isna(disease['icd_code']):
            disease['icd_code'] = None
        if pd.isna(disease['foundation_uri']):
            disease['foundation_uri'] = None
        if pd.isna(disease['class_kind']):
            disease['class_kind'] = None
            
        diseases.append(disease)
    
    return diseases


def seed_to_supabase(diseases: list, batch_size: int = 500) -> int:
    """
    Seed diseases to Supabase database
    
    Args:
        diseases: List of disease dictionaries
        batch_size: Number of records per batch insert
        
    Returns:
        Number of records inserted
    """
    from models.database import get_db_client
    
    print(f"Connecting to Supabase...")
    db = get_db_client()
    
    print(f"Seeding {len(diseases)} diseases to Supabase...")
    
    total_inserted = 0
    total_batches = (len(diseases) + batch_size - 1) // batch_size
    
    for i in range(0, len(diseases), batch_size):
        batch = diseases[i:i + batch_size]
        batch_num = (i // batch_size) + 1
        
        try:
            response = db.client.table("diseases").insert(batch).execute()
            inserted = len(response.data) if response.data else 0
            total_inserted += inserted
            print(f"  Batch {batch_num}/{total_batches}: Inserted {inserted} records")
        except Exception as e:
            print(f"  Batch {batch_num}/{total_batches}: Error - {str(e)}")
    
    return total_inserted


def main():
    parser = argparse.ArgumentParser(description='Seed ICD-11 diseases to Supabase')
    parser.add_argument('--convert-only', action='store_true', help='Only convert XLSX to CSV')
    parser.add_argument('--seed-only', action='store_true', help='Only seed from existing CSV')
    args = parser.parse_args()
    
    # Get the base directory
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    xlsx_path = os.path.join(base_dir, ICD11_XLSX_PATH)
    csv_path = os.path.join(base_dir, ICD11_CSV_PATH)
    
    print("=" * 60)
    print("ICD-11 Disease Seeding Script")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Step 1: Convert XLSX to CSV (unless seed-only)
    if not args.seed_only:
        if not os.path.exists(xlsx_path):
            print(f"ERROR: XLSX file not found: {xlsx_path}")
            sys.exit(1)
        
        df = convert_xlsx_to_csv(xlsx_path, csv_path)
    else:
        if not os.path.exists(csv_path):
            print(f"ERROR: CSV file not found: {csv_path}")
            print("Run without --seed-only to convert XLSX first")
            sys.exit(1)
        
        print(f"Reading existing CSV: {csv_path}")
        df = pd.read_csv(csv_path)
    
    print()
    print(f"Total records in dataset: {len(df)}")
    
    # If convert-only, stop here
    if args.convert_only:
        print()
        print("Conversion complete (--convert-only specified)")
        return
    
    # Step 2: Prepare diseases for seeding
    print()
    print("Preparing diseases for seeding...")
    diseases = prepare_diseases_for_seeding(df)
    print(f"Prepared {len(diseases)} disease records")
    
    # Show summary
    epidemic_count = sum(1 for d in diseases if d['is_epidemic'])
    leaf_count = sum(1 for d in diseases if d['is_leaf'])
    print(f"  - Epidemic-prone diseases: {epidemic_count}")
    print(f"  - Leaf nodes (specific diseases): {leaf_count}")
    
    # Step 3: Seed to Supabase
    print()
    try:
        inserted = seed_to_supabase(diseases)
        print()
        print(f"Successfully inserted {inserted} records to Supabase")
    except Exception as e:
        print(f"ERROR: Failed to seed to Supabase: {str(e)}")
        print("Make sure SUPABASE_URL and SUPABASE_KEY are set in your .env file")
        sys.exit(1)
    
    print()
    print("=" * 60)
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)


if __name__ == "__main__":
    main()
