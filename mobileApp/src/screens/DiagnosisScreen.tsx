import React, {useState} from 'react';
import {
  Alert,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import {PatientData} from './PatientRegistrationScreen';

export interface DiagnosisData {
  medicalHistory: string;
  enrollmentDate: string;
  incidentDate: string;
}

export interface CompletePatientData extends PatientData {
  medicalHistory: string;
  enrollmentDate: string;
  incidentDate: string;
}

interface DiagnosisScreenProps {
  patientData: PatientData;
  onSubmit: (completeData: CompletePatientData) => void;
  onBack?: () => void;
}

const DiagnosisScreen: React.FC<DiagnosisScreenProps> = ({
  patientData,
  onSubmit,
  onBack,
}) => {
  const [medicalHistory, setMedicalHistory] = useState('');
  const today = new Date().toISOString().split('T')[0];

  const handleSubmit = () => {
    // Validation
    if (!medicalHistory.trim() || medicalHistory.trim().length < 10) {
      Alert.alert(
        'Error',
        'Please enter medical history/diagnosis (at least 10 characters)',
      );
      return;
    }

    const completeData: CompletePatientData = {
      ...patientData,
      medicalHistory: medicalHistory.trim(),
      enrollmentDate: today,
      incidentDate: today,
    };

    onSubmit(completeData);
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled">
        <Text style={styles.title}>Add Medical History</Text>
        <Text style={styles.subtitle}>
          Patient: {patientData.firstName} {patientData.lastName}
        </Text>

        <View style={styles.patientInfo}>
          <Text style={styles.infoLabel}>Phone:</Text>
          <Text style={styles.infoValue}>{patientData.phoneNumber}</Text>
        </View>

        {patientData.aadharCard && (
          <View style={styles.patientInfo}>
            <Text style={styles.infoLabel}>Aadhar:</Text>
            <Text style={styles.infoValue}>{patientData.aadharCard}</Text>
          </View>
        )}

        <View style={styles.form}>
          <Text style={styles.label}>
            Medical History / Diagnosis <Text style={styles.required}>*</Text>
          </Text>
          <Text style={styles.helperText}>
            Describe symptoms, diagnosis, and relevant medical history
          </Text>
          <TextInput
            style={styles.textArea}
            value={medicalHistory}
            onChangeText={setMedicalHistory}
            placeholder="Enter detailed medical history, symptoms, diagnosis, and treatment plan..."
            placeholderTextColor="#999"
            multiline
            numberOfLines={8}
            textAlignVertical="top"
          />

          <View style={styles.charCount}>
            <Text
              style={[
                styles.charCountText,
                medicalHistory.length < 10 && styles.charCountError,
              ]}>
              {medicalHistory.length} characters (minimum 10)
            </Text>
          </View>

          <View style={styles.buttonContainer}>
            {onBack && (
              <TouchableOpacity
                style={styles.backButton}
                onPress={onBack}>
                <Text style={styles.backButtonText}>Back</Text>
              </TouchableOpacity>
            )}

            <TouchableOpacity
              style={[styles.button, !onBack && styles.buttonFull]}
              onPress={handleSubmit}>
              <Text style={styles.buttonText}>Submit & Continue</Text>
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  scrollContent: {
    padding: 20,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 18,
    color: '#666',
    marginBottom: 16,
  },
  patientInfo: {
    flexDirection: 'row',
    backgroundColor: '#fff',
    padding: 12,
    borderRadius: 8,
    marginBottom: 8,
  },
  infoLabel: {
    fontSize: 14,
    color: '#666',
    fontWeight: '600',
    width: 80,
  },
  infoValue: {
    fontSize: 14,
    color: '#333',
    flex: 1,
  },
  form: {
    width: '100%',
    marginTop: 16,
  },
  label: {
    fontSize: 16,
    color: '#333',
    marginBottom: 4,
    fontWeight: '500',
  },
  required: {
    color: '#f44336',
  },
  helperText: {
    fontSize: 14,
    color: '#999',
    marginBottom: 8,
  },
  textArea: {
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    minHeight: 150,
    color: '#333',
  },
  charCount: {
    alignItems: 'flex-end',
    marginTop: 4,
    marginBottom: 16,
  },
  charCountText: {
    fontSize: 12,
    color: '#4CAF50',
  },
  charCountError: {
    color: '#f44336',
  },
  buttonContainer: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 24,
  },
  button: {
    flex: 1,
    backgroundColor: '#4CAF50',
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
  },
  buttonFull: {
    flex: 1,
  },
  buttonText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: '600',
  },
  backButton: {
    flex: 1,
    backgroundColor: '#fff',
    borderWidth: 2,
    borderColor: '#ddd',
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
  },
  backButtonText: {
    color: '#666',
    fontSize: 18,
    fontWeight: '600',
  },
});

export default DiagnosisScreen;
