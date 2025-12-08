import {useEffect, useState, useRef, useCallback} from 'react';
import {Platform, PermissionsAndroid, Alert} from 'react-native';
import Geolocation from 'react-native-geolocation-service';
import {locationService, LocationSample} from '../services/LocationService';

export interface LocationCoords {
  latitude: number;
  longitude: number;
  altitude: number | null;
  accuracy: number;
  altitudeAccuracy: number | null;
  heading: number | null;
  speed: number | null;
  timestamp: number;
}

export interface LocationError {
  code: number;
  message: string;
}

export interface UseLocationOptions {
  /** Patient UMID - required for patient location tracking */
  patientUmid?: number;
  /** Doctor ID - required for doctor location tracking */
  doctorId?: string;
  /** Whether to auto-sync locations to backend (default: true) */
  autoSync?: boolean;
}

export interface UseLocationReturn {
  location: LocationCoords | null;
  error: LocationError | null;
  loading: boolean;
  permissionGranted: boolean;
  requestPermission: () => Promise<boolean>;
  startTracking: (options?: UseLocationOptions) => void;
  stopTracking: () => void;
  isTracking: boolean;
  /** Manually flush pending locations to backend */
  flushLocations: () => Promise<void>;
  /** Number of pending location samples */
  pendingCount: number;
}

// Generate a device ID that stays constant during app session
// In a production app, you'd want to persist this using AsyncStorage
let sessionDeviceId: string | null = null;

const getDeviceId = (): string => {
  if (!sessionDeviceId) {
    sessionDeviceId = `device-${Date.now()}-${Math.random().toString(36).substring(2, 10)}`;
    console.log('[Location] Generated session device ID:', sessionDeviceId);
  }
  return sessionDeviceId;
};

export const useLocation = (): UseLocationReturn => {
  const [location, setLocation] = useState<LocationCoords | null>(null);
  const [error, setError] = useState<LocationError | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [permissionGranted, setPermissionGranted] = useState<boolean>(false);
  const [isTracking, setIsTracking] = useState<boolean>(false);
  const [pendingCount, setPendingCount] = useState<number>(0);
  const watchId = useRef<number | null>(null);
  const deviceIdRef = useRef<string | null>(null);
  const trackingOptionsRef = useRef<UseLocationOptions>({});

  // Initialize device ID
  useEffect(() => {
    deviceIdRef.current = getDeviceId();
  }, []);

  // Update pending count periodically
  useEffect(() => {
    const interval = setInterval(() => {
      setPendingCount(locationService.getQueueSize());
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  // Check if location permission is granted
  const checkPermission = useCallback(async (): Promise<boolean> => {
    if (Platform.OS === 'ios') {
      try {
        const authStatus = await Geolocation.requestAuthorization('always');
        const granted =
          authStatus === 'granted' || authStatus === 'whenInUse';
        setPermissionGranted(granted);
        return granted;
      } catch (err) {
        console.error('iOS permission error:', err);
        setPermissionGranted(false);
        return false;
      }
    }

    if (Platform.OS === 'android') {
      try {
        const granted = await PermissionsAndroid.check(
          PermissionsAndroid.PERMISSIONS.ACCESS_FINE_LOCATION,
        );
        setPermissionGranted(granted);
        return granted;
      } catch (err) {
        console.error('Android permission check error:', err);
        setPermissionGranted(false);
        return false;
      }
    }

    return false;
  }, []);

  // Request location permission
  const requestPermission = useCallback(async (): Promise<boolean> => {
    setLoading(true);
    setError(null);

    try {
      if (Platform.OS === 'ios') {
        const authStatus = await Geolocation.requestAuthorization('always');
        const granted =
          authStatus === 'granted' || authStatus === 'whenInUse';
        setPermissionGranted(granted);
        setLoading(false);

        if (!granted) {
          Alert.alert(
            'Permission Denied',
            'Location permission is required for this app to function properly. Please enable it in Settings.',
          );
        }

        return granted;
      }

      if (Platform.OS === 'android') {
        // Request fine location permission
        const fineLocationGranted = await PermissionsAndroid.request(
          PermissionsAndroid.PERMISSIONS.ACCESS_FINE_LOCATION,
          {
            title: 'Location Permission',
            message: 'This app needs access to your location.',
            buttonNeutral: 'Ask Me Later',
            buttonNegative: 'Cancel',
            buttonPositive: 'OK',
          },
        );

        if (fineLocationGranted === PermissionsAndroid.RESULTS.GRANTED) {
          // Request background location permission for Android 10+
          if (Platform.Version >= 29) {
            const backgroundGranted = await PermissionsAndroid.request(
              PermissionsAndroid.PERMISSIONS.ACCESS_BACKGROUND_LOCATION,
              {
                title: 'Background Location Permission',
                message:
                  'This app needs access to your location even when the app is closed or not in use.',
                buttonNeutral: 'Ask Me Later',
                buttonNegative: 'Cancel',
                buttonPositive: 'OK',
              },
            );
            const granted =
              backgroundGranted === PermissionsAndroid.RESULTS.GRANTED;
            setPermissionGranted(granted);
            setLoading(false);
            return granted;
          }

          setPermissionGranted(true);
          setLoading(false);
          return true;
        }

        setPermissionGranted(false);
        setLoading(false);
        Alert.alert(
          'Permission Denied',
          'Location permission is required for this app to function properly.',
        );
        return false;
      }
    } catch (err) {
      console.error('Permission request error:', err);
      setError({
        code: -1,
        message: 'Failed to request location permission',
      });
      setPermissionGranted(false);
      setLoading(false);
      return false;
    }

    setLoading(false);
    return false;
  }, []);

  // Start continuous location tracking
  const startTracking = useCallback(
    (options: UseLocationOptions = {}) => {
      if (isTracking) {
        console.log('Already tracking location');
        return;
      }

      if (!permissionGranted) {
        Alert.alert(
          'Permission Required',
          'Please grant location permission first.',
        );
        return;
      }

      // Store options for use in location updates
      trackingOptionsRef.current = {
        autoSync: true, // Default to auto-sync
        ...options,
      };

      setError(null);

      watchId.current = Geolocation.watchPosition(
        position => {
          const coords: LocationCoords = {
            latitude: position.coords.latitude,
            longitude: position.coords.longitude,
            altitude: position.coords.altitude,
            accuracy: position.coords.accuracy,
            altitudeAccuracy: position.coords.altitudeAccuracy,
            heading: position.coords.heading,
            speed: position.coords.speed,
            timestamp: position.timestamp,
          };
          setLocation(coords);
          setError(null);
          console.log('Location updated:', coords);

          // Auto-sync to backend if enabled
          const opts = trackingOptionsRef.current;
          if (opts.autoSync !== false && deviceIdRef.current) {
            const sample: LocationSample = {
              device_id: deviceIdRef.current,
              patient_umid: opts.patientUmid,
              doctor_id: opts.doctorId,
              subject_type: opts.doctorId ? 'doctor' : 'patient',
              timestamp: new Date(position.timestamp).toISOString(),
              latitude: position.coords.latitude,
              longitude: position.coords.longitude,
              accuracy: position.coords.accuracy,
              altitude: position.coords.altitude ?? undefined,
              speed: position.coords.speed ?? undefined,
              bearing: position.coords.heading ?? undefined,
            };
            locationService.addSample(sample);
            setPendingCount(locationService.getQueueSize());
          }
        },
        err => {
          console.error('Location error:', err);
          setError({
            code: err.code,
            message: err.message,
          });
        },
        {
          enableHighAccuracy: true,
          distanceFilter: 10, // Update every 10 meters
          interval: 5000, // Update every 5 seconds (Android)
          fastestInterval: 2000, // Fastest update interval (Android)
          showLocationDialog: true,
          forceRequestLocation: true,
        },
      );

      setIsTracking(true);
      console.log('Started tracking location');
    },
    [permissionGranted, isTracking],
  );

  // Stop location tracking
  const stopTracking = useCallback(() => {
    if (watchId.current !== null) {
      Geolocation.clearWatch(watchId.current);
      watchId.current = null;
      setIsTracking(false);
      console.log('Stopped tracking location');

      // Flush any remaining location samples
      locationService.flush().then(() => {
        setPendingCount(locationService.getQueueSize());
      });
    }
  }, []);

  // Manually flush pending locations
  const flushLocations = useCallback(async () => {
    await locationService.flush();
    setPendingCount(locationService.getQueueSize());
  }, []);

  // Check permission on mount
  useEffect(() => {
    checkPermission();
  }, [checkPermission]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (watchId.current !== null) {
        Geolocation.clearWatch(watchId.current);
      }
      // Flush any remaining samples
      locationService.flush();
    };
  }, []);

  return {
    location,
    error,
    loading,
    permissionGranted,
    requestPermission,
    startTracking,
    stopTracking,
    isTracking,
    flushLocations,
    pendingCount,
  };
};
