import {useEffect, useState, useRef, useCallback} from 'react';
import {Platform, PermissionsAndroid, Alert} from 'react-native';
import Geolocation from 'react-native-geolocation-service';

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

export interface UseLocationReturn {
  location: LocationCoords | null;
  error: LocationError | null;
  loading: boolean;
  permissionGranted: boolean;
  requestPermission: () => Promise<boolean>;
  startTracking: () => void;
  stopTracking: () => void;
  isTracking: boolean;
}

export const useLocation = (): UseLocationReturn => {
  const [location, setLocation] = useState<LocationCoords | null>(null);
  const [error, setError] = useState<LocationError | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [permissionGranted, setPermissionGranted] = useState<boolean>(false);
  const [isTracking, setIsTracking] = useState<boolean>(false);
  const watchId = useRef<number | null>(null);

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
  const startTracking = useCallback(() => {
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
  }, [permissionGranted, isTracking]);

  // Stop location tracking
  const stopTracking = useCallback(() => {
    if (watchId.current !== null) {
      Geolocation.clearWatch(watchId.current);
      watchId.current = null;
      setIsTracking(false);
      console.log('Stopped tracking location');
    }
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
  };
};
