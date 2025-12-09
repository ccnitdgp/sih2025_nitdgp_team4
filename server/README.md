# UMID Health Backend

Backend API for UMID-based migrant health tracking system built with FastAPI and PostgreSQL.

## Features

- **User Management**: Multi-role system (SuperAdmin, Admin, Doctor, OrgUser, Migrant)
- **UMID Generation**: Unique migrant health IDs in format `UMID-####-####-####`
- **Migrant Registration**: Track migrant health data with optional Aadhar/ABHA integration
- **Organisation Management**: Link migrants to employers/contractors
- **Consultations**: Doctor-patient appointments with medical history tracking
- **Geofencing**: Movement restrictions with breach alerts
- **Location Tracking**: Real-time location logging from mobile apps
- **Analytics**: Dashboard statistics for Admin/SuperAdmin

## Tech Stack

- **Framework**: FastAPI
- **Database**: PostgreSQL (with PostGIS for geospatial)
- **Auth**: HTTP Basic Authentication
- **ORM**: SQLAlchemy

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Start PostgreSQL and API
docker-compose up -d

# Seed initial data
docker-compose exec api python scripts/seed_data.py
```

### Local Development

1. Start PostgreSQL:
```bash
docker-compose up -d db
```

2. Install dependencies:
```bash
pip install -e .
# or with uv
uv pip install -e .
```

3. Set environment variables:
```bash
export DATABASE_URL=postgresql://umid:umid_secret@localhost:5432/umid_health
```

4. Run the server:
```bash
uvicorn app.main:app --reload
```

5. Seed initial data:
```bash
python scripts/seed_data.py
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Authentication

The API uses HTTP Basic Authentication. Include credentials in the `Authorization` header:

```
Authorization: Basic base64(phone:password)
```

### Default Users (after seeding)

| Role | Phone | Password |
|------|-------|----------|
| Super Admin | 9999999999 | admin123 |
| District Admin | 8888888880 | admin123 |

## API Endpoints

### Auth
- `POST /auth/login` - Login with phone/password
- `GET /auth/me` - Get current user info
- `POST /auth/change-password` - Change password

### Districts
- `GET /districts` - List districts
- `POST /districts` - Create district (SuperAdmin only)

### Users
- `GET /users` - List users
- `POST /users` - Create user
- `POST /users/doctor` - Create doctor with profile

### Migrants
- `GET /migrants` - List migrants
- `POST /migrants` - Create migrant (generates UMID)
- `GET /migrants/{id}` - Get migrant by ID
- `GET /migrants/by-umid/{umid}` - Get migrant by UMID

### Organisations
- `GET /organisations` - List organisations
- `POST /organisations` - Create organisation
- `POST /organisations/{id}/migrants/{migrant_id}` - Link migrant
- `DELETE /organisations/{id}/migrants/{migrant_id}` - Unlink migrant

### Consultations
- `GET /consultations` - List consultations
- `POST /consultations` - Create consultation
- `GET /consultations/migrant/{id}/history` - Get migrant history

### Geofences
- `GET /geofences` - List geofences
- `POST /geofences` - Create geofence
- `GET /geofences/migrant/{id}/active` - Get active geofence

### Locations
- `POST /locations` - Log location (triggers geofence check)
- `POST /locations/batch` - Batch location update
- `GET /locations/migrant/{id}` - Get location history

### Alerts
- `GET /alerts` - List alerts
- `GET /alerts/active` - List active alerts
- `POST /alerts/{id}/acknowledge` - Acknowledge alert
- `POST /alerts/{id}/resolve` - Resolve alert

### Analytics
- `GET /analytics/dashboard` - Dashboard stats
- `GET /analytics/districts` - District-wise stats
- `GET /analytics/organisations` - Organisation-wise stats
- `GET /analytics/diseases` - Disease stats
- `GET /analytics/alerts/summary` - Alert summary

## Role Permissions

| Action | SuperAdmin | Admin | Doctor | OrgUser |
|--------|------------|-------|--------|---------|
| Create Users | ✅ | ✅ (district) | ❌ | ❌ |
| Create Migrants | ✅ | ✅ | ✅ | ❌ |
| Create Organisations | ✅ | ✅ (district) | ❌ | ❌ |
| Link Migrants to Org | ✅ | ✅ | ❌ | ✅ (own org) |
| Create Geofences | ✅ | ✅ | ❌ | ❌ |
| View Analytics | ✅ | ✅ (district) | ❌ | ❌ |
| Create Consultations | ✅ | ✅ | ✅ | ❌ |

## Data Scoping

- **SuperAdmin**: Access to all data across the state
- **Admin**: Access limited to their assigned district
- **Doctor**: Access to consultations they created and migrants in their district
- **OrgUser**: Access limited to their organisation's migrants

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| DATABASE_URL | PostgreSQL connection string | postgresql://umid:umid_secret@localhost:5432/umid_health |
| SECRET_KEY | Application secret key | changeme_in_production |

## License

Proprietary - State Government of Kerala

