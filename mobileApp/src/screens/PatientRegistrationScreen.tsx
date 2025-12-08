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

export interface PatientData {
  firstName: string;
  lastName: string;
  phoneNumber: string;
  aadharCard?: string;
  athitiId?: string;
  awazId?: string;
}

interface PatientRegistrationScreenProps {
  onRegister: (patientData: PatientData) => void;
  onSkip?: () => void;
}

const PatientRegistrationScreen: React.FC<
  PatientRegistrationScreenProps
> = ({onRegister, onSkip}) => {
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [aadharCard, setAadharCard] = useState('');
  const [athitiId, setAthitiId] = useState('');
  const [awazId, setAwazId] = useState('');

  const handleRegister = () => {
    // Validation
    if (!firstName.trim()) {
      Alert.alert('Error', 'Please enter first name');
      return;
    }
    if (!lastName.trim()) {
      Alert.alert('Error', 'Please enter last name');
      return;
    }
    if (!phoneNumber.trim() || phoneNumber.length < 10) {
      Alert.alert('Error', 'Please enter a valid 10-digit phone number');
      return;
    }

    const patientData: PatientData = {
      firstName: firstName.trim(),
      lastName: lastName.trim(),
      phoneNumber: phoneNumber.trim(),
      aadharCard: aadharCard.trim() || undefined,
      athitiId: athitiId.trim() || undefined,
      awazId: awazId.trim() || undefined,
    };

    onRegister(patientData);
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled">
        <Text style={styles.title}>Patient Registration</Text>
        <Text style={styles.subtitle}>Enter patient details to continue</Text>

        <View style={styles.form}>
          <Text style={styles.label}>
            First Name <Text style={styles.required}>*</Text>
          </Text>
          <TextInput
            style={styles.input}
            value={firstName}
            onChangeText={setFirstName}
            placeholder="Enter first name"
            placeholderTextColor="#999"
          />

          <Text style={styles.label}>
            Last Name <Text style={styles.required}>*</Text>
          </Text>
          <TextInput
            style={styles.input}
            value={lastName}
            onChangeText={setLastName}
            placeholder="Enter last name"
            placeholderTextColor="#999"
          />

          <Text style={styles.label}>
            Phone Number <Text style={styles.required}>*</Text>
          </Text>
          <TextInput
            style={styles.input}
            value={phoneNumber}
            onChangeText={setPhoneNumber}
            placeholder="Enter 10-digit phone number"
            placeholderTextColor="#999"
            keyboardType="phone-pad"
            maxLength={10}
          />

          <Text style={styles.sectionTitle}>Optional IDs</Text>

          <Text style={styles.label}>Aadhar Card Number</Text>
          <TextInput
            style={styles.input}
            value={aadharCard}
            onChangeText={setAadharCard}
            placeholder="Enter Aadhar number (optional)"
            placeholderTextColor="#999"
            keyboardType="number-pad"
            maxLength={12}
          />

          <Text style={styles.label}>Athiti ID</Text>
          <TextInput
            style={styles.input}
            value={athitiId}
            onChangeText={setAthitiId}
            placeholder="Enter Athiti ID (optional)"
            placeholderTextColor="#999"
          />

          <Text style={styles.label}>Awaz ID</Text>
          <TextInput
            style={styles.input}
            value={awazId}
            onChangeText={setAwazId}
            placeholder="Enter Awaz ID (optional)"
            placeholderTextColor="#999"
          />

          <TouchableOpacity style={styles.button} onPress={handleRegister}>
            <Text style={styles.buttonText}>Continue</Text>
          </TouchableOpacity>

          {onSkip && (
            <TouchableOpacity style={styles.skipButton} onPress={onSkip}>
              <Text style={styles.skipButtonText}>Skip for now</Text>
            </TouchableOpacity>
          )}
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
    fontSize: 16,
    color: '#666',
    marginBottom: 24,
  },
  form: {
    width: '100%',
  },
  label: {
    fontSize: 16,
    color: '#333',
    marginBottom: 8,
    fontWeight: '500',
  },
  required: {
    color: '#f44336',
  },
  input: {
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#ddd',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    marginBottom: 16,
    color: '#333',
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    marginTop: 16,
    marginBottom: 12,
  },
  button: {
    backgroundColor: '#4CAF50',
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
    marginTop: 24,
  },
  buttonText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: '600',
  },
  skipButton: {
    padding: 12,
    alignItems: 'center',
    marginTop: 12,
  },
  skipButtonText: {
    color: '#666',
    fontSize: 16,
  },
});

export default PatientRegistrationScreen;
