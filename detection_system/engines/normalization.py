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
import json

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rapidfuzz import fuzz, process
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
from google import genai
from google.genai import types

from config import (
    FUZZY_MATCH_THRESHOLD,
    GEOCODING_USER_AGENT,
    GEOCODING_TIMEOUT,
    GEOCODING_RATE_LIMIT,
    GEMINI_API_KEY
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
        self.synonyms = {}  # Disease synonyms for enhanced matching
        
        # Initialize geocoder
        self.geolocator = Nominatim(
            user_agent=GEOCODING_USER_AGENT,
            timeout=GEOCODING_TIMEOUT
        )
        self.geocode = RateLimiter(
            self.geolocator.geocode,
            min_delay_seconds=GEOCODING_RATE_LIMIT
        )
        
        # Caches
        self.geocache = {}  # Geocoding results cache
        self.icd_cache = {}  # Gemini ICD-11 lookup cache
        
        # Gemini client for ICD-11 fallback
        self.gemini_client = None
        if GEMINI_API_KEY:
            try:
                self.gemini_client = genai.Client(api_key=GEMINI_API_KEY)
            except:
                self.gemini_client = None
        
        # Load synonyms
        self._load_synonyms()
        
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
    
    def _load_synonyms(self):
        """Load disease synonyms from JSON file"""
        synonyms_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data",
            "disease_synonyms.json"
        )
        
        if os.path.exists(synonyms_path):
            try:
                with open(synonyms_path, 'r', encoding='utf-8') as f:
                    self.synonyms = json.load(f)
                print(f"Loaded synonyms for {len(self.synonyms)} diseases")
            except Exception as e:
                print(f"Error loading synonyms: {e}")
                self.synonyms = {}
        else:
            print(f"Synonyms file not found at {synonyms_path}")
            self.synonyms = {}
    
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
        
        # Add synonyms from JSON file
        if clean in self.synonyms:
            variants.extend(self.synonyms[clean])
        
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
        2. Exact match on variants (synonyms + prefixes)
        3. Exact match on aliases
        4. Fuzzy match (75% threshold for better coverage)
        5. Gemini + Google Search fallback
        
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
        
        # Generate search variants (includes synonyms)
        search_terms = self._get_search_variants(disease_name)
        search_terms.extend(aliases)
        
        # Try exact match on all variants first
        for term in search_terms:
            clean_term = self._clean_title(term)
            if clean_term in self.disease_lookup:
                match = self.disease_lookup[clean_term]
                # Check if it has a valid ICD code
                if self._has_valid_icd_code(match):
                    return match
        
        # If no exact match with valid ICD, try fuzzy matching with lower threshold (75%)
        best_match = None
        for term in search_terms:
            clean_term = self._clean_title(term)
            match = self._fuzzy_match(clean_term, threshold=75)
            if match and self._has_valid_icd_code(match):
                return match
            elif match and not best_match:
                # Keep best match even if no ICD code (for fallback)
                best_match = match
        
        # If we have a match but no valid ICD code, try Gemini fallback
        if best_match:
            print(f"  Found '{best_match.get('title')}' but no valid ICD code, trying Gemini fallback...")
            gemini_result = self._gemini_icd_fallback(disease_name)
            if gemini_result:
                return gemini_result
            # Return the match anyway (at least we have the title)
            return best_match
        
        # Last resort: Try Gemini + Google Search fallback
        gemini_result = self._gemini_icd_fallback(disease_name)
        if gemini_result:
            return gemini_result
        
        return None
    
    def _has_valid_icd_code(self, disease: Dict) -> bool:
        """
        Check if disease has a valid ICD-11 code
        
        Args:
            disease: Disease dictionary
            
        Returns:
            True if has valid ICD code
        """
        icd_code = disease.get('icd_code')
        if not icd_code:
            return False
        
        icd_str = str(icd_code).strip()
        return icd_str not in ['', 'nan', 'None', 'null']
    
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
    
    def _gemini_icd_fallback(self, disease_name: str) -> Optional[Dict]:
        """
        Use Gemini + Google Search to find ICD-11 code as fallback
        
        Args:
            disease_name: Disease name to look up
            
        Returns:
            Disease dictionary if found, None otherwise
        """
        if not self.gemini_client:
            print(f"  ⚠ Gemini fallback not available (no API key)")
            return None
        
        # Check cache first
        cache_key = disease_name.lower()
        if cache_key in self.icd_cache:
            return self.icd_cache[cache_key]
        
        try:
            print(f"  🔍 Gemini fallback searching for: {disease_name}")
            
            # Build prompt for Gemini
            prompt = f"""What is the most common ICD-11 code for the disease '{disease_name}'?

Search the web for the answer. Return ONLY the ICD-11 code (e.g., '1A40', '1E32', '1D20') without any explanation.

If the disease can have multiple codes, return the most general/common one.
If you cannot find a code, return 'NOT_FOUND'.

Examples:
- Gastroenteritis → 1A40
- Cholera → 1A00
- Dengue fever → 1D20
- Influenza → 1E32
- Viral flu → 1E32"""
            
            # Create content for Gemini
            contents = [
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=prompt)],
                ),
            ]
            
            # Configure with Google Search tool
            tools = [types.Tool(googleSearch=types.GoogleSearch())]
            generate_content_config = types.GenerateContentConfig(
                temperature=0.1,
                tools=tools,
                max_output_tokens=100,
            )
            
            # Generate response using flash-lite model
            response = self.gemini_client.models.generate_content(
                model="gemini-2.0-flash-exp",
                contents=contents,
                config=generate_content_config,
            )
            
            # Parse response
            icd_code = response.text.strip()
            
            # Clean up response (remove markdown, extra text)
            lines = icd_code.split('\n')
            for line in lines:
                line = line.strip().strip('`').strip()
                # Look for ICD code pattern (alphanumeric, 3-8 chars)
                if line and len(line) >= 3 and len(line) <= 8 and line[0].isdigit():
                    icd_code = line
                    break
            
            icd_code = icd_code.strip('`').strip()
            
            print(f"  📝 Gemini returned: {icd_code}")
            
            # Validate it looks like an ICD code
            if icd_code and icd_code != 'NOT_FOUND' and len(icd_code) >= 3 and len(icd_code) <= 10:
                # Try to find this ICD code in our database
                for disease in self.disease_data:
                    db_icd = str(disease.get('icd_code', '')).strip()
                    if db_icd == icd_code:
                        # Cache and return
                        self.icd_cache[cache_key] = disease
                        print(f"  ✓ Gemini fallback SUCCESS: {disease_name} → {icd_code} ({disease.get('title', '')})")
                        return disease
                
                # If code not in database, create a minimal record
                fallback_disease = {
                    'icd_code': icd_code,
                    'title': disease_name,
                    'title_clean': self._clean_title(disease_name)
                }
                self.icd_cache[cache_key] = fallback_disease
                print(f"  ⚠ Gemini found code {icd_code} but not in local database: {disease_name}")
                return fallback_disease
                
        except Exception as e:
            print(f"  ❌ Gemini fallback error for '{disease_name}': {str(e)}")
        
        # Cache null result to avoid repeated lookups
        self.icd_cache[cache_key] = None
        return None
    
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
