# Arogyam FastAPI Backend

This backend provides a simple FastAPI service for ingesting and storing
time-series geolocation data sent from the Android (React Native) app.

## Setup

From the project root (`/Users/manasnanivadekar/SIH/Arogyam`):

```bash
cd /Users/manasnanivadekar/SIH/Arogyam
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\\Scripts\\activate
pip install -r backend/requirements.txt
```

By default, the backend uses a local SQLite database file `locations.db`
in the project root. To point it to another database (for example Postgres),
set the `AROGYAM_BACKEND_DATABASE_URL` environment variable, e.g.:

```bash
export AROGYAM_BACKEND_DATABASE_URL="postgresql+psycopg2://user:password@localhost:5432/arogyam"
```

## Running the server

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

You can then open the interactive API docs at:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## API: Store time-series geolocation data

### Endpoint

- **Method**: `POST`
- **Path**: `/api/v1/locations`
- **Body**: a batch of location samples

### Request body schema

```json
{
  "samples": [
    {
      "device_id": "device-123",
      "timestamp": "2025-12-08T12:34:56Z",
      "latitude": 10.12345,
      "longitude": 76.12345,
      "accuracy": 5.0,
      "altitude": 12.3,
      "speed": 1.5,
      "bearing": 90.0
    }
  ]
}
```

- **device_id**: identifier of the device or user.
- **timestamp**: ISO-8601 timestamp (preferably in UTC).
- **latitude / longitude**: GPS coordinates.
- **accuracy / altitude / speed / bearing**: optional; include them if you have them.

### Example Android / React Native usage

Send a batch of samples from the app:

```ts
await fetch("http://<your-server-host>:8000/api/v1/locations", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
  },
  body: JSON.stringify({
    samples: [
      {
        device_id: "device-123",
        timestamp: new Date().toISOString(),
        latitude,
        longitude,
        accuracy,
        altitude,
        speed,
        bearing,
      },
    ],
  }),
});
```

This will persist all provided points into the `location_samples` table.


