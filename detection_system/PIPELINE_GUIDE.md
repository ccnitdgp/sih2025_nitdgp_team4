# Full Pipeline Implementation Guide

## What Was Built

A **complete disease detection pipeline** with a modern web UI that processes any text input (news articles OR symptom descriptions) through extraction, normalization, scoring, and optional database storage.

## Pipeline Stages

```
Input Text (Unified)
    ↓
1. EXTRACTION (Gemini LLM)
   - Extracts disease signals
   - Handles news articles AND symptom descriptions
   - Uses enhanced few-shot examples
   ↓
2. NORMALIZATION
   - Maps diseases to ICD-11 codes
   - Geocodes locations to coordinates
   ↓
3. SCORING
   - Calculates risk scores (0.0 - 1.0)
   - Classifies risk levels
   - Shows score changes
   ↓
4. DISPLAY
   - Shows all results in modern UI
   - Risk scores and classifications
   - Locations with coordinates
   ↓
5. DATABASE (Optional)
   - Saves signals to Supabase
   - Updates disease risk scores
   - Tracks score history
```

## Key Features

### 1. **Unified Input Handling**
- No separate modes for articles vs symptoms
- Single LLM prompt handles both cases
- Enhanced few-shot examples guide the model

### 2. **Complete Pipeline**
- Full extraction → normalization → scoring flow
- Risk score calculation with WHO-inspired methods
- Classification: Baseline → Unverified Signal → Probable Event → Confirmed Outbreak

### 3. **Modern UI**
- Clean, minimal design with Tailwind CSS
- Real-time processing feedback
- Comprehensive results display
- Optional database save

## Files Modified

1. **`engines/extraction.py`**
   - Added symptom-based few-shot examples
   - Now handles differential diagnosis for symptoms
   - Unified prompt for all input types

2. **`api.py`**
   - Added full pipeline processing
   - Integrated scoring engine
   - Optional database save functionality
   - Enhanced response models with risk scores

3. **`static/index.html`**
   - Updated UI to show risk scores
   - Added risk classification badges
   - Database save checkbox
   - Multiple example loader

4. **`test_pipeline.py`**
   - Updated with diverse test cases
   - Tests both articles and symptoms

## Running the System

### Start the Web UI
```bash
python start_server.py
```

Then open: http://localhost:8000

### Test the Pipeline
```bash
python test_pipeline.py
```

## Example Inputs

### News Article
```
Title: WHO reports cholera outbreak in Nigeria
Text: The World Health Organization has confirmed 250 new cholera cases in Lagos, 
Nigeria over the past two weeks. At least 15 deaths have been reported.
```

### Symptom Description
```
Title: Patient symptoms
Text: Patient visited Maharashtra 3 days ago for a wedding. Since then experiencing 
high fever, severe stomach ache, vomiting, and diarrhea.
```

## Output

For each detected disease:
- ✓ Disease name and ICD-11 code
- ✓ Severity (low/medium/high/critical)
- ✓ Status (suspected/confirmed/ongoing/contained)
- ✓ Case/death counts
- ✓ **Risk score (0.0000 - 1.0000)**
- ✓ **Risk classification**
- ✓ Locations with coordinates
- ✓ Key phrases/symptoms

## Risk Classifications

| Score Range | Classification | Meaning |
|-------------|----------------|---------|
| 0.0 - 0.1 | Baseline | Normal state |
| 0.1 - 0.4 | Unverified Signal | Potential concern |
| 0.4 - 0.8 | Probable Event | Significant event |
| 0.8 - 1.0 | Confirmed Outbreak | Major outbreak |

## Technical Details

- **LLM**: Google Gemini 2.0 Flash Lite
- **Disease Codes**: ICD-11 (11,000+ diseases)
- **Geocoding**: Nominatim (OpenStreetMap)
- **Scoring**: WHO Rapid Risk Assessment inspired
- **Database**: Supabase (PostgreSQL)

## Architecture

- **Backend**: FastAPI (async, modern Python)
- **Frontend**: HTML + Tailwind CSS (no frameworks)
- **Engines**: Modular design (extraction, normalization, scoring)
- **Simple**: Clean, working code - no complexity

## What's Next?

The system is production-ready for:
1. Processing news articles for disease surveillance
2. Analyzing symptom descriptions for differential diagnosis
3. Tracking disease risk scores over time
4. Geographic disease mapping

All with a single unified interface!


