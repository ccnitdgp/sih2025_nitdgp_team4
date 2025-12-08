# DHIS2 Kerala State Health MVP - Docker Deployment

Complete DHIS2 instance with PostGIS support for GIS/Maps analytics.

## Files Created

- `docker-compose.yml` - Main orchestration file
- `.env` - Environment configuration
- `dhis2.conf` - DHIS2 application settings
- `nginx.conf` - Reverse proxy configuration

## Quick Start

### 1. Start the Stack

```bash
docker compose up -d
```

### 2. Monitor Startup (takes 2-5 minutes)

```bash
docker compose logs -f dhis2-web
```

**Wait for:** `INFO  StartupRoutineExecutor - All startup routines done`

### 3. Verify Services

```bash
docker compose ps
```

All services should show as "healthy" or "running".

## Access DHIS2

- **URL:** http://localhost
- **Direct URL:** http://localhost:8080
- **Username:** `admin`
- **Password:** `district`

## Verify Maps Module

1. Login to DHIS2
2. Click the **Apps** menu (9-dot icon, top-right)
3. Select **"Maps"**
4. You should see the GIS interface with layer controls

**API Verification:**
```bash
curl -u admin:district http://localhost/api/system/info | grep -i "postgis"
```

## Useful Commands

### View Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f dhis2-web
docker compose logs -f dhis2-db
```

### Restart Services
```bash
docker compose restart
```

### Stop Everything
```bash
docker compose down
```

### Stop and Remove Data (⚠️ Warning: Deletes all data)
```bash
docker compose down -v
```

### Check Database PostGIS Extension
```bash
docker exec -it dhis2-postgres psql -U dhis -d dhis2 -c "SELECT PostGIS_version();"
```

## Performance Tuning

Current settings are optimized for **4GB RAM server**.

For **8GB RAM**, edit `docker-compose.yml`:

```yaml
JAVA_OPTS: >-
  -Xms4096m -Xmx6144m
  -XX:+UseG1GC
  -XX:MaxGCPauseMillis=200
```

## Troubleshooting

### DHIS2 Won't Start
```bash
# Check database is ready
docker compose logs dhis2-db

# Restart DHIS2 service
docker compose restart dhis2-web
```

### Port Already in Use
If port 80 or 8080 is occupied:

```bash
# Check what's using the port
lsof -i :80
lsof -i :8080

# Or modify ports in docker-compose.yml
# Change "80:80" to "8081:80" for example
```

### Can't Access Maps
Verify PostGIS is installed:
```bash
docker exec -it dhis2-postgres psql -U dhis -d dhis2 -c "\dx"
```

Should show `postgis` extension.

## Default Credentials

### Database
- User: `dhis`
- Password: `dhis@kerala2024`
- Database: `dhis2`

### DHIS2 Admin
- Username: `admin`
- Password: `district`

**⚠️ Change these in production!**

## System Requirements

- Docker Engine 20.10+
- Docker Compose V2
- 4-8GB RAM
- 20GB+ disk space

## Kerala State Health MVP Features

This deployment includes:
- ✅ Full DHIS2 2.41.0 (stable)
- ✅ PostGIS for geospatial analytics
- ✅ Maps/GIS module enabled
- ✅ Nginx reverse proxy
- ✅ Persistent data volumes
- ✅ Health checks
- ✅ Optimized for small servers

## Next Steps

1. Change admin password after first login
2. Configure organizational units (Kerala districts)
3. Set up data elements for health indicators
4. Import facility coordinates for mapping
5. Create dashboards and analytics

## Support

For DHIS2 documentation: https://docs.dhis2.org/
