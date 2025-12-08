"""
Configuration file for Arogyam Disease Detection System
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Supabase Configuration
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

# Gemini API Configuration
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Gemini Model Configuration
GEMINI_MODEL = "gemini-2.0-flash-lite"

# Scoring Parameters
DECAY_DAYS = 3
DECAY_RATE = 0.10
FUZZY_MATCH_THRESHOLD = 85

# File Paths
ICD11_XLSX_PATH = "data/LinearizationMiniOutput-MMS-en.xlsx"
ICD11_CSV_PATH = "data/icd11_diseases.csv"

# Geocoding Configuration
GEOCODING_USER_AGENT = "arogyam-detection-system"
GEOCODING_TIMEOUT = 10
GEOCODING_RATE_LIMIT = 1

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FILE = "detection_system.log"
