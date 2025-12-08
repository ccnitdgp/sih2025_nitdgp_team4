# Arogyam Disease Detection System

A news-driven disease intelligence system that extracts health signals from RSS feeds, normalizes them to ICD-11 codes, and maintains risk scores in Supabase with time decay.

## System Architecture

```
RSS Feeds (13 sources)
       │
       ▼
┌─────────────────┐
│  Feed Fetcher   │  → Collects latest articles
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Extraction    │  → Gemini LLM extracts structured data
│     Engine      │     (diseases, locations, severity, counts)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Normalization   │  → Maps to ICD-11 codes + geocodes locations
│     Engine      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Score Engine   │  → Updates risk scores in Supabase
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Supabase DB   │  → Disease registry with scores
└─────────────────┘
```

## Setup

### 1. Install Dependencies

```bash
cd detection_system
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create a `.env` file in the `detection_system` directory:

```bash
# Supabase Configuration
SUPABASE_URL=your-project-url.supabase.co
SUPABASE_KEY=your-anon-key

# Gemini API Configuration
GEMINI_API_KEY=your-gemini-api-key
```

### 3. Create Database Tables

Run the SQL commands in `scripts/create_tables.sql` in your Supabase SQL Editor.

### 4. Seed the Disease Database

First, convert the ICD-11 XLSX to CSV:
```bash
python scripts/seed_diseases.py --convert-only
```

Then seed to Supabase:
```bash
python scripts/seed_diseases.py
```

## Usage

### Run the Detection Pipeline

```bash
# Full pipeline
python scripts/run_detection.py

# With options
python scripts/run_detection.py --max-articles 5 --verbose

# Dry run (no database changes)
python scripts/run_detection.py --dry-run --verbose

# Skip time decay
python scripts/run_detection.py --skip-decay
```

### Run Tests

```bash
python tests/test_engines.py
```

### Test Individual Engines

```bash
# Test feed fetcher
python engines/feed_fetcher.py

# Test extraction engine
python engines/extraction.py

# Test normalization engine
python engines/normalization.py

# Test scoring engine
python engines/scoring.py
```

## Project Structure

```
detection_system/
├── data/
│   ├── LinearizationMiniOutput-MMS-en.xlsx  # ICD-11 source data
│   └── icd11_diseases.csv                    # Converted CSV (generated)
├── engines/
│   ├── __init__.py
│   ├── feed_fetcher.py      # RSS feed collection
│   ├── extraction.py        # Gemini LLM extraction
│   ├── normalization.py     # ICD-11 matching + geocoding
│   └── scoring.py           # Risk score calculations
├── models/
│   ├── __init__.py
│   ├── schemas.py           # Pydantic models
│   └── database.py          # Supabase client
├── scripts/
│   ├── __init__.py
│   ├── create_tables.sql    # Supabase table definitions
│   ├── seed_diseases.py     # Database seeding script
│   └── run_detection.py     # Main pipeline script
├── tests/
│   ├── __init__.py
│   ├── test_rss_feeds.py    # RSS feed tests
│   └── test_engines.py      # Engine unit tests
├── config.py                # Configuration settings
├── rssfeeds.py              # RSS feed definitions
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

## Risk Score Classification

| Score Range | Classification | Description |
|-------------|----------------|-------------|
| 0.0 - 0.1 | Baseline | No recent signals |
| 0.1 - 0.4 | Unverified Signal | Initial reports, needs verification |
| 0.4 - 0.8 | Probable Event | Multiple sources, growing concern |
| 0.8 - 1.0 | Confirmed Outbreak | Official confirmation, high activity |

## Scoring Algorithm

### Score Increment
When a signal is detected:
- Base increment = severity_weight × status_weight × credibility_factor
- Case boost = min(0.15, log10(case_count) × 0.05)
- Death boost = min(0.20, log10(death_count + 1) × 0.08)

### Time Decay
- Score decays by 10% every 3 days without new signals
- Formula: `new_score = current_score × (1 - 0.10)^periods`

## RSS Sources

The system monitors 13 verified healthcare RSS sources:
- WHO News
- CDC Emerging Infectious Diseases
- FDA MedWatch
- The Lancet
- New England Journal of Medicine
- Nature Medicine
- And more...

## License

Part of the Arogyam project.
