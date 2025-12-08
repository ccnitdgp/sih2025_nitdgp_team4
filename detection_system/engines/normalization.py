"""
Normalization Engine
Maps extracted disease names to ICD-11 codes and geocodes locations

This engine normalizes the extracted data:
1. Disease names -> ICD-11 codes (using fuzzy matching)
2. Locations -> Latitude/Longitude coordinates (using geocoding)
"""

import os
import sys
from typing import Optional, List, Dict, Tuple
import re

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rapidfuzz import fuzz, process
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

from config import (
    FUZZY_MATCH_THRESHOLD,
    GEOCODING_USER_AGENT,
    GEOCODING_TIMEOUT,
    GEOCODING_RATE_LIMIT
)
from models.schemas import Location, DiseaseSignal


class NormalizationEngine:
    """
    Normalizes extracted disease and location data
    """
    
    def __init__(self, disease_data: List[Dict] = None):
        """
        Initialize the normalization engine
        
        Args:
            disease_data: List of disease dictionaries from database.
                          Will be loaded from database if not provided.
        """
        self.disease_data = disease_data
        self.disease_lookup = {}  # title_clean -> disease record
        self.disease_titles = []  # List of all clean titles for fuzzy matching
        
        # Initialize geocoder
        self.geolocator = Nominatim(
            user_agent=GEOCODING_USER_AGENT,
            timeout=GEOCODING_TIMEOUT
        )
        self.geocode = RateLimiter(
            self.geolocator.geocode,
            min_delay_seconds=GEOCODING_RATE_LIMIT
        )
        
        # Cache for geocoding results
        self.geocache = {}
        
        # Build disease lookup if data provided
        if self.disease_data:
            self._build_disease_lookup()
    
    def load_diseases_from_database(self):
        """Load disease data from Supabase"""
        from models.database import get_db_client
        
        print("Loading diseases from database...")
        db = get_db_client()
        self.disease_data = db.get_all_diseases()
        self._build_disease_lookup()
        print(f"Loaded {len(self.disease_data)} diseases")
    
    def load_diseases_from_csv(self, csv_path: str):
        """
        Load disease data from CSV file (for offline use)
        
        Args:
            csv_path: Path to the CSV file
        """
        import pandas as pd
        
        print(f"Loading diseases from CSV: {csv_path}")
        df = pd.read_csv(csv_path)
        
        self.disease_data = df.to_dict('records')
        self._build_disease_lookup()
        print(f"Loaded {len(self.disease_data)} diseases")
    
    def _build_disease_lookup(self):
        """Build lookup dictionaries for fast disease matching"""
        self.disease_lookup = {}
        self.disease_titles = []
        
        for disease in self.disease_data:
            # Get clean title
            title_clean = disease.get('title_clean', '')
            if not title_clean:
                # Create clean title if not present
                title = disease.get('title', '')
                title_clean = self._clean_title(title)
            
            if title_clean:
                self.disease_lookup[title_clean] = disease
                self.disease_titles.append(title_clean)
        
        print(f"Built lookup with {len(self.disease_lookup)} entries")
    
    def _clean_title(self, title: str) -> str:
        """
        Clean a title for matching
        Removes dashes, quotes, extra spaces and converts to lowercase
        """
        if not title:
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
    
    def _get_search_variants(self, disease_name: str) -> List[str]:
        """
        Generate search variants for a disease name
        Helps match variations like "Hepatitis B" vs "Acute Hepatitis B"
        
        Args:
            disease_name: Original disease name
            
        Returns:
            List of search variants
        """
        variants = [disease_name]
        clean = self._clean_title(disease_name)
        
        if clean and clean not in variants:
            variants.append(clean)
        
        # Add common prefixes for better matching
        prefixes = ["acute", "chronic", "primary", "secondary"]
        for prefix in prefixes:
            if not clean.startswith(prefix):
                variants.append(f"{prefix} {clean}")
        
        return variants
    
    # ========================================================================
    # Disease Normalization
    # ========================================================================
    
    def normalize_disease(
        self,
        disease_name: str,
        aliases: List[str] = None
    ) -> Optional[Dict]:
        """
        Normalize a disease name to ICD-11 code
        
        Uses multi-tier matching with search variants:
        1. Exact match on original name
        2. Exact match on variants (acute/chronic prefixes)
        3. Exact match on aliases
        4. Fuzzy match (85% threshold)
        5. Fuzzy match on variants
        
        Args:
            disease_name: Disease name to normalize
            aliases: Alternative names/aliases for the disease
            
        Returns:
            Disease dictionary from database or None if not found
        """
        if not self.disease_lookup:
            print("Warning: Disease lookup not initialized. Call load_diseases_* first.")
            return None
        
        aliases = aliases or []
        
        # Generate search variants
        search_terms = self._get_search_variants(disease_name)
        search_terms.extend(aliases)
        
        # Try exact match on all variants first
        for term in search_terms:
            clean_term = self._clean_title(term)
            if clean_term in self.disease_lookup:
                return self.disease_lookup[clean_term]
        
        # If no exact match, try fuzzy matching
        for term in search_terms:
            clean_term = self._clean_title(term)
            match = self._fuzzy_match(clean_term)
            if match:
                return match
        
        return None
    
    def _fuzzy_match(self, query: str, threshold: int = None) -> Optional[Dict]:
        """
        Perform fuzzy matching against disease titles
        
        Args:
            query: Search query
            threshold: Minimum match score (0-100)
            
        Returns:
            Best matching disease dictionary or None
        """
        threshold = threshold or FUZZY_MATCH_THRESHOLD
        
        if not query or not self.disease_titles:
            return None
        
        # Use rapidfuzz for fast fuzzy matching
        result = process.extractOne(
            query,
            self.disease_titles,
            scorer=fuzz.token_sort_ratio
        )
        
        if result and result[1] >= threshold:
            matched_title = result[0]
            return self.disease_lookup.get(matched_title)
        
        return None
    
    def search_diseases(self, query: str, limit: int = 10) -> List[Tuple[Dict, int]]:
        """
        Search for diseases matching a query
        
        Args:
            query: Search query
            limit: Maximum results to return
            
        Returns:
            List of (disease_dict, score) tuples
        """
        clean_query = self._clean_title(query)
        
        if not clean_query or not self.disease_titles:
            return []
        
        results = process.extract(
            clean_query,
            self.disease_titles,
            scorer=fuzz.token_sort_ratio,
            limit=limit
        )
        
        matched = []
        for title, score, _ in results:
            disease = self.disease_lookup.get(title)
            if disease:
                matched.append((disease, score))
        
        return matched
    
    # ========================================================================
    # Location Normalization (Geocoding)
    # ========================================================================
    
    def normalize_location(self, location: Location) -> Dict:
        """
        Geocode a location to get coordinates
        
        Args:
            location: Location object with name, type, country
            
        Returns:
            Dictionary with name, latitude, longitude
        """
        # Build query
        if location.country and location.country.lower() != location.name.lower():
            query = f"{location.name}, {location.country}"
        else:
            query = location.name
        
        # Check cache
        cache_key = query.lower()
        if cache_key in self.geocache:
            return self.geocache[cache_key]
        
        # Geocode
        result = {
            "name": location.name,
            "country": location.country,
            "latitude": None,
            "longitude": None
        }
        
        try:
            geo_result = self.geocode(query)
            if geo_result:
                result["latitude"] = geo_result.latitude
                result["longitude"] = geo_result.longitude
        except (GeocoderTimedOut, GeocoderServiceError) as e:
            print(f"    Geocoding error for '{query}': {str(e)}")
        except Exception as e:
            print(f"    Unexpected geocoding error for '{query}': {str(e)}")
        
        # Cache result
        self.geocache[cache_key] = result
        
        return result
    
    def normalize_locations(self, locations: List[Location]) -> List[Dict]:
        """
        Geocode multiple locations
        
        Args:
            locations: List of Location objects
            
        Returns:
            List of location dictionaries with coordinates
        """
        return [self.normalize_location(loc) for loc in locations]
    
    # ========================================================================
    # Full Signal Normalization
    # ========================================================================
    
    def normalize_signal(self, signal: DiseaseSignal) -> Tuple[Optional[Dict], List[Dict]]:
        """
        Normalize a complete disease signal
        
        Args:
            signal: DiseaseSignal object from extraction
            
        Returns:
            Tuple of (disease_dict, list_of_geocoded_locations)
        """
        # Normalize disease
        disease = self.normalize_disease(
            signal.disease_name,
            signal.disease_aliases
        )
        
        # Normalize locations
        locations = self.normalize_locations(signal.locations)
        
        return disease, locations


def get_normalization_engine() -> NormalizationEngine:
    """Get a NormalizationEngine instance"""
    return NormalizationEngine()


# ============================================================================
# CLI for testing
# ============================================================================

if __name__ == "__main__":
    from datetime import datetime
    
    print("=" * 60)
    print("Normalization Engine Test")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Initialize engine
    engine = NormalizationEngine()
    
    # Try to load from CSV first (faster for testing)
    csv_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data",
        "icd11_diseases.csv"
    )
    
    if os.path.exists(csv_path):
        engine.load_diseases_from_csv(csv_path)
    else:
        print("CSV not found, trying database...")
        try:
            engine.load_diseases_from_database()
        except Exception as e:
            print(f"Could not load diseases: {e}")
            print("Run seed_diseases.py first or ensure CSV exists")
            sys.exit(1)
    
    # Test disease normalization
    print()
    print("Testing disease normalization:")
    print("-" * 50)
    
    test_diseases = [
        ("Cholera", []),
        ("COVID-19", ["coronavirus", "SARS-CoV-2"]),
        ("Dengue fever", ["dengue"]),
        ("Malaria", []),
        ("Unknown Disease XYZ", [])
    ]
    
    for name, aliases in test_diseases:
        result = engine.normalize_disease(name, aliases)
        if result:
            print(f"\n  '{name}' -> ICD: {result.get('icd_code')} - {result.get('title')[:50]}")
        else:
            print(f"\n  '{name}' -> No match found")
    
    # Test fuzzy search
    print()
    print("\nTesting fuzzy search for 'tuberculosis':")
    print("-" * 50)
    
    search_results = engine.search_diseases("tuberculosis", limit=5)
    for disease, score in search_results:
        print(f"  Score {score}: {disease.get('icd_code')} - {disease.get('title')[:50]}")
    
    # Test geocoding
    print()
    print("\nTesting geocoding:")
    print("-" * 50)
    
    test_locations = [
        Location(name="Lagos", type="city", country="Nigeria"),
        Location(name="New Delhi", type="city", country="India"),
        Location(name="Brazil", type="country", country="Brazil"),
    ]
    
    for loc in test_locations:
        result = engine.normalize_location(loc)
        print(f"\n  '{loc.name}, {loc.country}':")
        print(f"    Lat: {result['latitude']}, Lon: {result['longitude']}")
    
    print()
    print("=" * 60)
    print(f"Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
