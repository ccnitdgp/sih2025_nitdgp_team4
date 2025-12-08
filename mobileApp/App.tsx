import React, { useState } from 'react';
import { Alert, ActivityIndicator, View, StyleSheet } from 'react-native';
import { StreamVideo } from '@stream-io/video-react-native-sdk';
import VideoCallScreen from './src/screens/VideoCallScreen';
import PatientRegistrationScreen, {
  PatientData,
} from './src/screens/PatientRegistrationScreen';
import DiagnosisScreen, {
  CompletePatientData,
} from './src/screens/DiagnosisScreen';
import client from './src/streamConfig';

type AppState = 'registration' | 'diagnosis' | 'video-call';

const BACKEND_URL = 'http://172.16.88.106:8080'; // DHIS2 backend

const App = () => {
  const [currentState, setCurrentState] = useState<AppState>('registration');
  const [patientData, setPatientData] = useState<PatientData | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [createdPatientInfo, setCreatedPatientInfo] = useState<{
    umid: string;
  } | null>(null);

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

      // Store UMID for display
      if (result.umid) {
        setCreatedPatientInfo({ umid: result.umid });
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
        onSkip={() => setCurrentState('video-call')}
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
    return (
      <StreamVideo client={client}>
        <VideoCallScreen />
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
