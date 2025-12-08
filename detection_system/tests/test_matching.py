"""Quick test to diagnose disease matching issue"""
import sys
sys.path.insert(0, '.')

from engines.normalization import NormalizationEngine

print("=" * 60)
print("Disease Matching Diagnostic Test")
print("=" * 60)

# Load engine
engine = NormalizationEngine()

# Load from CSV
print("\n1. Loading diseases from CSV...")
try:
    engine.load_diseases_from_csv('data/icd11_diseases.csv')
    print(f"   Loaded {len(engine.disease_data)} diseases")
    print(f"   Lookup has {len(engine.disease_lookup)} entries")
except Exception as e:
    print(f"   ERROR: {e}")
    sys.exit(1)

# Show some sample diseases
print("\n2. Sample diseases in lookup:")
for i, (title_clean, disease) in enumerate(list(engine.disease_lookup.items())[:10]):
    print(f"   '{title_clean}' -> {disease.get('icd_code', 'NO_CODE')}")

# Test common disease names that were unmatched
print("\n3. Testing common disease names:")
test_names = [
    "Hepatitis B",
    "Tuberculosis",
    "Cancer",
    "HIV",
    "Malaria",
    "Dengue",
    "COVID-19",
    "Influenza"
]

for name in test_names:
    result = engine.normalize_disease(name)
    if result:
        print(f"   ✓ '{name}' -> {result.get('icd_code')} - {result.get('title')[:40]}")
    else:
        print(f"   ✗ '{name}' -> NO MATCH")
        # Try fuzzy search
        search_results = engine.search_diseases(name, limit=3)
        if search_results:
            print(f"      Suggestions:")
            for disease, score in search_results[:3]:
                print(f"        {score}%: {disease.get('title')[:40]}")

print("\n" + "=" * 60)
