# Backend Integration with Detection System

## Overview

The backend now integrates disease detection capabilities from the `detection_system` module. Both systems run on a single FastAPI server.

## Setup

1. **Install dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   - Copy `.env.example` to `.env`
   - Add your API keys:
     - `GEMINI_API_KEY` - for disease extraction
     - `SUPABASE_URL` and `SUPABASE_KEY` - for detection database (optional)
     - Other existing backend variables

3. **Run the server:**
   ```bash
   cd backend
   python -m backend.main
   ```
   or
   ```bash
   uvicorn backend.main:app --reload
   ```

## API Endpoints

### Detection System Routes

- **POST /api/detection/process** - Process article for disease detection
  ```json
  {
    "text": "Article text to analyze",
    "title": "Optional title",
    "save_to_db": false
  }
  ```

- **GET /api/detection/health** - Check detection system health

### Existing Backend Routes

All existing routes remain unchanged:
- `/api/v1/patients` - Patient management
- `/api/v1/appointments` - Appointment management
- `/api/v1/locations` - Location tracking
- `/api/v1/calls` - Video call sessions
- `/api/v1/whatsapp/messages` - WhatsApp messaging
- `/stream/video/token` - Stream video tokens

## Architecture

```
backend/
├── main.py                 # FastAPI app with all routes
├── detection_service.py    # Service layer for detection system
├── dhis2_service.py        # DHIS2 integration
├── whatsapp_service.py     # WhatsApp integration
├── models.py               # Database models
├── schemas.py              # Pydantic schemas
└── config.py               # Configuration

detection_system/
├── engines/                # Detection engines (imported by backend)
│   ├── extraction.py
│   ├── normalization.py
│   ├── scoring.py
│   ├── credibility.py
│   ├── bayesian.py
│   ├── clustering.py
│   └── validation.py
├── models/                 # Detection database models
└── data/                   # ICD-11 disease database
```

## How It Works

1. Backend server starts and initializes detection service
2. Detection service loads all engines from `detection_system/engines`
3. API routes in `main.py` call `detection_service` methods
4. Detection service uses engines to process requests
5. Results are returned to the client

## Port Configuration

Both systems now run on **port 8000** (single server).

The old `detection_system/api.py` is no longer used as the main server. Detection logic remains in `detection_system/` but is called by the backend.

## Development

- Backend handles all API requests
- Detection logic stays in `detection_system/`
- Service layer (`detection_service.py`) bridges the two
- Both databases can run independently (DHIS2 + Supabase)
