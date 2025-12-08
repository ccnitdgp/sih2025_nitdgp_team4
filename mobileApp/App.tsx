import React, {useState, useEffect, useCallback} from 'react';
import {Alert, ActivityIndicator, View, StyleSheet} from 'react-native';
import {StreamVideo, StreamVideoClient} from '@stream-io/video-react-native-sdk';
import VideoCallScreen from './src/screens/VideoCallScreen';
import PatientRegistrationScreen, {
  PatientData,
} from './src/screens/PatientRegistrationScreen';
import DiagnosisScreen, {
  CompletePatientData,
} from './src/screens/DiagnosisScreen';
import {
  initializeStreamClient,
  disconnectStreamClient,
} from './src/streamConfig';
import {useLocation} from './src/hooks/useLocation';

type AppState = 'registration' | 'diagnosis' | 'video-call';

const BACKEND_URL = 'http://172.16.88.106:8000'; // Backend API

const App = () => {
  const [currentState, setCurrentState] = useState<AppState>('registration');
  const [patientData, setPatientData] = useState<PatientData | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createdPatientInfo, setCreatedPatientInfo] = useState<{
    umid: string;
  } | null>(null);
  const [streamClient, setStreamClient] = useState<StreamVideoClient | null>(
    null,
  );

  // Location tracking hook
  const {
    permissionGranted: locationPermissionGranted,
    requestPermission: requestLocationPermission,
    startTracking: startLocationTracking,
    stopTracking: stopLocationTracking,
    isTracking: isLocationTracking,
  } = useLocation();

  // Request location permission on app startup
  useEffect(() => {
    const requestPermissions = async () => {
      if (!locationPermissionGranted) {
        console.log('[App] Requesting location permission');
        const granted = await requestLocationPermission();
        if (granted) {
          console.log('[App] Location permission granted');
        } else {
          console.log('[App] Location permission denied');
        }
      }
    };
    requestPermissions();
  }, [locationPermissionGranted, requestLocationPermission]);

  // Start location tracking when patient is registered
  useEffect(() => {
    if (
      createdPatientInfo?.umid &&
      locationPermissionGranted &&
      !isLocationTracking
    ) {
      console.log(
        '[App] Starting continuous location tracking for patient:',
        createdPatientInfo.umid,
      );
      startLocationTracking({
        patientUmid: parseInt(createdPatientInfo.umid, 10),
        autoSync: true,
      });
    }
  }, [
    createdPatientInfo,
    locationPermissionGranted,
    isLocationTracking,
    startLocationTracking,
  ]);

  // Cleanup stream client and location tracking on unmount
  useEffect(() => {
    return () => {
      if (streamClient) {
        disconnectStreamClient(streamClient);
      }
      if (isLocationTracking) {
        console.log('[App] Stopping location tracking on unmount');
        stopLocationTracking();
      }
    };
  }, [streamClient, isLocationTracking, stopLocationTracking]);

  // Initialize stream client with a user ID
  const initializeClient = useCallback(
    (userId: string, userName?: string) => {
      // Disconnect existing client if any
      if (streamClient) {
        disconnectStreamClient(streamClient);
      }

      console.log('[App] Initializing Stream client for user:', userId);
      const client = initializeStreamClient(userId, userName);
      setStreamClient(client);
      return client;
    },
    [streamClient],
  );

  const handlePatientRegistration = (data: PatientData) => {
    setPatientData(data);
    setCurrentState('diagnosis');
  };

  const handleDiagnosisSubmit = async (completeData: CompletePatientData) => {
    setIsSubmitting(true);

    try {
      // Submit to backend DHIS2 API
      const response = await fetch(`${BACKEND_URL}/api/v1/patients`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          first_name: completeData.firstName,
          last_name: completeData.lastName,
          phone_number: completeData.phoneNumber,
          medical_history: completeData.medicalHistory,
          enrollment_date: completeData.enrollmentDate,
          incident_date: completeData.incidentDate,
          aadhar_card: completeData.aadharCard,
          athiti_id: completeData.athitiId,
          awaz_id: completeData.awazId,
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to create patient');
      }

      const result = await response.json();

      console.log('Patient created successfully:', result);

      // Store UMID for display and Stream client initialization
      if (result.umid) {
        setCreatedPatientInfo({umid: result.umid});

        // Initialize Stream client with patient UMID
        const patientName = `${completeData.firstName} ${completeData.lastName}`;
        initializeClient(result.umid, patientName);
      } else {
        // Fallback: generate a random user ID
        const fallbackId = `patient-${Date.now()}`;
        console.log('[App] No UMID received, using fallback ID:', fallbackId);
        initializeClient(
          fallbackId,
          `${completeData.firstName} ${completeData.lastName}`,
        );
      }

      Alert.alert(
        'Success!',
        result.umid
          ? `Patient registered with UMID: ${result.umid}. You can now make a video call.`
          : 'Patient registered successfully! You can now make a video call.',
        [
          {
            text: 'OK',
            onPress: () => setCurrentState('video-call'),
          },
        ],
      );
    } catch (error: any) {
      console.error('Error creating patient:', error);
      Alert.alert(
        'Error',
        error.message || 'Failed to register patient. Please try again.',
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleBackToDiagnosis = () => {
    setCurrentState('diagnosis');
  };

  const handleBackToRegistration = () => {
    setCurrentState('registration');
  };

  // Handle skip - initialize with a temporary user ID
  const handleSkipRegistration = () => {
    const tempUserId = `guest-${Date.now()}`;
    console.log('[App] Skipping registration, using temp ID:', tempUserId);
    initializeClient(tempUserId, 'Guest User');

    // Start location tracking for guest user
    if (locationPermissionGranted && !isLocationTracking) {
      console.log('[App] Starting location tracking for guest user');
      startLocationTracking({
        doctorId: tempUserId, // Use as doctor ID since no patient UMID
        autoSync: true,
      });
    }

    setCurrentState('video-call');
  };

  if (isSubmitting) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#4CAF50" />
      </View>
    );
  }

  if (currentState === 'registration') {
    return (
      <PatientRegistrationScreen
        onRegister={handlePatientRegistration}
        onSkip={handleSkipRegistration}
      />
    );
  }

  if (currentState === 'diagnosis' && patientData) {
    return (
      <DiagnosisScreen
        patientData={patientData}
        onSubmit={handleDiagnosisSubmit}
        onBack={handleBackToRegistration}
      />
    );
  }

  if (currentState === 'video-call') {
    // Wait for stream client to be initialized
    if (!streamClient) {
      return (
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#4CAF50" />
        </View>
      );
    }

    return (
      <StreamVideo client={streamClient}>
        <VideoCallScreen patientUmid={createdPatientInfo?.umid} />
      </StreamVideo>
    );
  }

  return null;
};

const styles = StyleSheet.create({
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#f5f5f5',
  },
});

export default App;
