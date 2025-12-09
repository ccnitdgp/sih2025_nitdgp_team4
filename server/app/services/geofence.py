"""Geofence Service - handles geofence validation and breach detection."""

import math
import logging
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime

from app.models.geofence import Geofence
from app.models.alert import Alert, AlertStatus
from app.models.migrant import Migrant

logger = logging.getLogger(__name__)


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance between two points using Haversine formula.
    Returns distance in meters.
    """
    R = 6371000  # Earth's radius in meters
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def check_geofence_breach(
    geofence: Geofence,
    latitude: float,
    longitude: float
) -> Tuple[bool, float]:
    """
    Check if a location is outside the geofence.
    Returns (is_breach, distance_from_center).
    """
    distance = haversine_distance(
        geofence.center_lat,
        geofence.center_lng,
        latitude,
        longitude
    )
    
    is_breach = distance > geofence.radius_meters
    return is_breach, distance


def get_active_geofence(db: Session, migrant_id) -> Optional[Geofence]:
    """Get active geofence for a migrant."""
    now = datetime.utcnow()
    
    return db.query(Geofence).filter(
        Geofence.migrant_id == migrant_id,
        Geofence.is_active == True,
        (Geofence.valid_until == None) | (Geofence.valid_until > now)
    ).first()


def process_location_for_geofence(
    db: Session,
    migrant_id,
    latitude: float,
    longitude: float,
    send_notifications: bool = True
) -> Optional[Alert]:
    """
    Process a location update and check for geofence breaches.
    Creates an alert if breach detected and sends notifications.
    Returns Alert if breach, None otherwise.
    """
    geofence = get_active_geofence(db, migrant_id)
    
    if not geofence:
        return None
    
    is_breach, distance = check_geofence_breach(geofence, latitude, longitude)
    
    if not is_breach:
        return None
    
    # Get migrant details for notifications
    migrant = db.query(Migrant).filter(Migrant.id == migrant_id).first()
    
    # Check if there's already an active alert for this geofence
    existing_alert = db.query(Alert).filter(
        Alert.migrant_id == migrant_id,
        Alert.geofence_id == geofence.id,
        Alert.status == AlertStatus.ACTIVE
    ).first()
    
    distance_from_fence = distance - geofence.radius_meters
    
    if existing_alert:
        # Update existing alert with new location
        existing_alert.breach_lat = latitude
        existing_alert.breach_lng = longitude
        existing_alert.distance_from_fence = distance_from_fence
        db.commit()
        return existing_alert
    
    # Create new alert
    alert = Alert(
        migrant_id=migrant_id,
        geofence_id=geofence.id,
        alert_type="geofence_breach",
        status=AlertStatus.ACTIVE,
        message=f"Migrant breached geofence. Distance from boundary: {distance_from_fence:.0f}m",
        breach_lat=latitude,
        breach_lng=longitude,
        distance_from_fence=distance_from_fence,
    )
    
    db.add(alert)
    db.commit()
    db.refresh(alert)
    
    # Send notifications (async in background ideally)
    if send_notifications and migrant:
        try:
            from app.services.notification import notification_service
            
            # Notify the migrant
            notification_service.notify_migrant_geofence_breach(migrant)
            logger.info(f"Breach notification sent to migrant {migrant.umid}")
            
            # Notify admins
            notification_service.notify_admin_geofence_breach(
                db=db,
                district_id=migrant.district_id,
                migrant=migrant,
                distance_from_fence=distance_from_fence
            )
            logger.info(f"Breach notification sent to admins for district {migrant.district_id}")
            
        except Exception as e:
            logger.error(f"Failed to send breach notifications: {e}")
    
    return alert

