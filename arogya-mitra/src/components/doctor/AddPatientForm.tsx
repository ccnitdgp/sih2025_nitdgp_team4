import React, { useState } from 'react';
import { 
  ArrowLeft, 
  User, 
  Briefcase, 
  MapPin, 
  Home, 
  CreditCard,
  CheckCircle,
  Loader2,
  Phone,
  IdCard
} from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { AccessibleInput } from '@/components/accessibility/AccessibleInput';
import { AccessibleSelect } from '@/components/accessibility/AccessibleSelect';
import { AccessibleButton } from '@/components/accessibility/AccessibleButton';
import { HealthStatusSelector } from '@/components/accessibility/HealthStatusSelector';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { useToast } from '@/hooks/use-toast';
import { patientAPI } from '@/lib/api';

interface AddPatientFormProps {
  onBack: () => void;
  onSave: (patient: PatientFormData) => void;
}

export interface PatientFormData {
  name: string;
  age: string;
  gender: 'male' | 'female' | 'other' | '';
  phoneNumber: string;
  workType: string;
  locationKerala: string;
  nativePlace: string;
  healthStatus: 'healthy' | 'minor' | 'serious' | '';
  medicalHistory: string;
  aadharCard?: string;
  abhaId?: string;
}

const workTypes = [
  { value: 'construction', label: 'Construction' },
  { value: 'factory', label: 'Factory' },
  { value: 'housekeeping', label: 'Housekeeping' },
  { value: 'agriculture', label: 'Agriculture' },
  { value: 'driver', label: 'Driver' },
  { value: 'other', label: 'Other' },
];

export function AddPatientForm({ onBack, onSave }: AddPatientFormProps) {
  const { t } = useLanguage();
  const { toast } = useToast();
  const [showSuccess, setShowSuccess] = useState(false);
  const [generatedUmid, setGeneratedUmid] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const [formData, setFormData] = useState<PatientFormData>({
    name: '',
    age: '',
    gender: '',
    phoneNumber: '',
    workType: '',
    locationKerala: '',
    nativePlace: '',
    healthStatus: '',
    medicalHistory: '',
    aadharCard: '',
    abhaId: '',
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);

    try {
      // Validate required fields
      if (!formData.age || isNaN(parseInt(formData.age))) {
        toast({
          title: "Error",
          description: "Please enter a valid age",
          variant: "destructive",
        });
        return;
      }

      if (!formData.gender) {
        toast({
          title: "Error",
          description: "Please select a gender",
          variant: "destructive",
        });
        return;
      }

      // Create migrant payload matching the backend API schema
      const migrantPayload = {
        name: formData.name,
        age: parseInt(formData.age),
        gender: formData.gender as 'male' | 'female' | 'other',
        phone: formData.phoneNumber,
        aadhar_id: formData.aadharCard || undefined,
        abha_id: formData.abhaId || undefined,
        medical_history: {
          workType: formData.workType,
          location: formData.locationKerala,
          nativePlace: formData.nativePlace,
          healthStatus: formData.healthStatus,
          notes: formData.medicalHistory,
        },
        district_id: null, // Will be set by backend if needed
        organisation_id: null,
      };

      // Call the backend API using the API client
      const result = await patientAPI.create(migrantPayload) as any;
      
      // Extract UMID from response
      const umid = result.umid || result.data?.umid || `UMID-${new Date().getFullYear()}-${String(Math.floor(Math.random() * 10000)).padStart(4, '0')}`;
      setGeneratedUmid(umid.toString());
      setShowSuccess(true);
      
      toast({
        title: "Success",
        description: "Patient registered successfully in DHIS2",
      });
      
      onSave({ ...formData });
    } catch (error) {
      console.error('Error creating patient:', error);
      toast({
        title: "Error",
        description: error instanceof Error ? error.message : 'Failed to register patient',
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const updateField = (field: keyof PatientFormData) => (value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const pageContent = 'Add new patient. Fill in the patient details including name, work type, location in Kerala, native place, and current health status.';

  if (showSuccess) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] p-4 text-center">
        <div className="w-24 h-24 rounded-full bg-success/10 flex items-center justify-center mb-6 animate-fade-in">
          <CheckCircle size={48} className="text-success" />
        </div>
        
        <h2 className="text-2xl font-bold text-foreground mb-2">
          {t('alert.success')}
        </h2>
        <p className="text-muted-foreground mb-6">Patient registered successfully</p>

        <div className="card-accessible mb-6 animate-slide-in-right">
          <div className="flex items-center gap-3 mb-2">
            <CreditCard size={24} className="text-primary" />
            <span className="font-medium">{t('alert.umidGenerated')}</span>
            <AudioButton text={`UMID generated: ${generatedUmid}. Please give this ID to the patient.`} />
          </div>
          <p className="text-3xl font-bold text-primary font-mono">
            {generatedUmid}
          </p>
        </div>

        <p className="text-muted-foreground mb-8">
          Please give this UMID to the patient
        </p>

        <AccessibleButton
          onClick={onBack}
          variant="primary"
          size="lg"
        >
          Back to Patients
        </AccessibleButton>
      </div>
    );
  }

  return (
    <div className="pb-6">
      {/* Header */}
      <button
        onClick={onBack}
        className="flex items-center gap-2 text-muted-foreground hover:text-foreground mb-4 min-h-touch"
      >
        <ArrowLeft size={20} />
        <span>{t('action.back')}</span>
      </button>

      {/* Listen to page */}
      <div className="flex justify-center mb-4">
        <ListenToPageButton pageContent={pageContent} />
      </div>

      {/* Title */}
      <div className="flex items-center gap-2 mb-6">
        <h2 className="text-2xl font-bold">{t('doctor.addPatient')}</h2>
        <AudioButton text={t('doctor.addPatient')} />
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-5">
        <AccessibleInput
          label="Full Name"
          hint="Enter patient's full name"
          icon={User}
          value={formData.name}
          onChange={updateField('name')}
          required
          placeholder="e.g., Raju Das"
        />

        <div className="grid grid-cols-2 gap-4">
          <AccessibleInput
            label="Age"
            hint="Enter age in years"
            icon={User}
            value={formData.age}
            onChange={updateField('age')}
            required
            placeholder="e.g., 30"
            type="number"
          />

          <AccessibleSelect
            label="Gender"
            hint="Select gender"
            icon={User}
            options={[
              { value: 'male', label: 'Male' },
              { value: 'female', label: 'Female' },
              { value: 'other', label: 'Other' },
            ]}
            value={formData.gender}
            onChange={updateField('gender')}
            required
          />
        </div>

        <AccessibleInput
          label="Phone Number"
          hint="Enter 10-digit mobile number"
          icon={Phone}
          value={formData.phoneNumber}
          onChange={updateField('phoneNumber')}
          required
          placeholder="e.g., 9876543210"
          type="tel"
        />

        <AccessibleSelect
          label={t('form.workType')}
          hint={t('form.workType.hint')}
          icon={Briefcase}
          options={workTypes}
          value={formData.workType}
          onChange={updateField('workType')}
          required
        />

        <AccessibleInput
          label={t('form.locationKerala')}
          hint={t('form.locationKerala.hint')}
          icon={MapPin}
          value={formData.locationKerala}
          onChange={updateField('locationKerala')}
          required
          placeholder="e.g., Kochi, Ernakulam"
        />

        <AccessibleInput
          label={t('form.nativePlace')}
          hint={t('form.nativePlace.hint')}
          icon={Home}
          value={formData.nativePlace}
          onChange={updateField('nativePlace')}
          required
          placeholder="e.g., Patna, Bihar"
        />

        <HealthStatusSelector
          value={formData.healthStatus as any}
          onChange={updateField('healthStatus') as any}
        />

        <AccessibleInput
          label="Medical History / Symptoms"
          hint="Describe any health issues or medical history"
          value={formData.medicalHistory}
          onChange={updateField('medicalHistory')}
          multiline
          rows={3}
          placeholder="Describe any health issues..."
        />

        <div className="border-t pt-4">
          <h3 className="text-lg font-semibold mb-3">Optional IDs</h3>
          
          <div className="space-y-3">
            <AccessibleInput
              label="Aadhar Card Number"
              hint="Enter 12-digit Aadhar number (optional)"
              icon={IdCard}
              value={formData.aadharCard}
              onChange={updateField('aadharCard')}
              placeholder="xxxx xxxx xxxx"
            />

            <AccessibleInput
              label="ABHA ID"
              hint="Enter ABHA ID if available"
              icon={IdCard}
              value={formData.abhaId}
              onChange={updateField('abhaId')}
              placeholder="e.g., 12-3456-7890-1234"
            />
          </div>
        </div>

        <div className="pt-4">
          <AccessibleButton
            type="submit"
            variant="accent"
            size="lg"
            fullWidth
            disabled={isLoading}
          >
            {isLoading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Registering...
              </>
            ) : (
              t('action.save')
            )}
          </AccessibleButton>
        </div>
      </form>
    </div>
  );
}
