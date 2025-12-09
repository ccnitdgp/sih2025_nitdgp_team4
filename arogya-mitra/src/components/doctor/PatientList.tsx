import React, { useState, useEffect } from 'react';
import { 
  Search, 
  Plus, 
  User, 
  MapPin, 
  Heart, 
  ChevronRight,
  AlertTriangle,
  Filter,
  Loader2
} from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { cn } from '@/lib/utils';
import { patientAPI } from '@/lib/api';
import { useToast } from '@/hooks/use-toast';

export interface Patient {
  id: string;
  umid: string;
  name: string;
  workType: string;
  locationKerala: string;
  nativePlace: string;
  healthStatus: 'healthy' | 'minor' | 'serious';
  symptoms?: string;
  flagged?: boolean;
  appointments: Appointment[];
}

export interface Appointment {
  id: string;
  date: string;
  diagnosis: string;
  observations?: string;
  medicines: string;
  followUp?: string;
  labTests?: string;
}

// Mock data for demo
const mockPatients: Patient[] = [
  {
    id: '1',
    umid: 'UMID-2024-0001',
    name: 'Rajesh Kumar',
    workType: 'construction',
    locationKerala: 'Kochi, Ernakulam',
    nativePlace: 'Patna, Bihar',
    healthStatus: 'minor',
    symptoms: 'Cough and cold for 3 days',
    appointments: [
      {
        id: 'a1',
        date: '2024-01-15',
        diagnosis: 'Common cold',
        medicines: 'Paracetamol 500mg, Cough syrup',
        followUp: '2024-01-20',
      }
    ]
  },
  {
    id: '2',
    umid: 'UMID-2024-0002',
    name: 'Mohammad Ali',
    workType: 'factory',
    locationKerala: 'Thiruvananthapuram',
    nativePlace: 'Kolkata, West Bengal',
    healthStatus: 'healthy',
    appointments: []
  },
  {
    id: '3',
    umid: 'UMID-2024-0003',
    name: 'Suresh Yadav',
    workType: 'driver',
    locationKerala: 'Kozhikode',
    nativePlace: 'Lucknow, UP',
    healthStatus: 'serious',
    symptoms: 'High fever, body pain',
    flagged: true,
    appointments: []
  },
];

interface PatientListProps {
  onAddPatient: () => void;
  onSelectPatient: (patient: Patient) => void;
}

export function PatientList({ onAddPatient, onSelectPatient }: PatientListProps) {
  const { t } = useLanguage();
  const { toast } = useToast();
  const [searchQuery, setSearchQuery] = useState('');
  const [patients, setPatients] = useState<Patient[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Fetch patients from API on mount
  useEffect(() => {
    const fetchPatients = async () => {
      try {
        setIsLoading(true);
        const response = await patientAPI.list({ limit: 100 }) as any;
        
        // Map backend migrant data to Patient interface
        const mappedPatients: Patient[] = (response || []).map((migrant: any) => ({
          id: migrant.id,
          umid: migrant.umid,
          name: migrant.name,
          workType: migrant.medical_history?.workType || 'Unknown',
          locationKerala: migrant.medical_history?.location || 'Unknown',
          nativePlace: migrant.medical_history?.nativePlace || 'Unknown',
          healthStatus: migrant.medical_history?.healthStatus || 'healthy',
          symptoms: migrant.medical_history?.notes || '',
          flagged: migrant.is_quarantined || false,
          appointments: [], // Will be populated when viewing patient details
        }));
        
        setPatients(mappedPatients);
      } catch (error) {
        console.error('Error fetching patients:', error);
        toast({
          title: "Error",
          description: "Failed to load patients. Using demo data.",
          variant: "destructive",
        });
        // Fallback to mock data on error
        setPatients(mockPatients);
      } finally {
        setIsLoading(false);
      }
    };

    fetchPatients();
  }, [toast]);

  const filteredPatients = patients.filter(p => 
    p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    p.umid.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const getHealthBadge = (status: Patient['healthStatus']) => {
    switch (status) {
      case 'healthy':
        return 'badge-success';
      case 'minor':
        return 'badge-warning';
      case 'serious':
        return 'badge-destructive';
    }
  };

  const pageContent = `Your patients. You have ${patients.length} registered patients. Use the add button to register a new patient.`;

  return (
    <div className="flex flex-col h-full">
      {/* Header with Add button */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <h2 className="text-xl font-bold">{t('doctor.patients')}</h2>
          <AudioButton text={t('doctor.patients')} size="sm" />
        </div>
        <button
          onClick={onAddPatient}
          className="btn-accent px-4 py-2 text-base"
          aria-label={t('doctor.addPatient')}
        >
          <Plus size={20} />
          <span className="hidden sm:inline">{t('action.add')}</span>
        </button>
      </div>

      {/* Listen to page */}
      <div className="flex justify-center mb-4">
        <ListenToPageButton pageContent={pageContent} />
      </div>

      {/* Search */}
      <div className="relative mb-4">
        <Search size={20} className="absolute left-4 top-1/2 -translate-y-1/2 text-muted-foreground" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder={t('doctor.searchPatient')}
          className="w-full pl-12 pr-4 py-3 rounded-xl border-2 border-input bg-card text-lg focus:border-primary focus:outline-none"
        />
      </div>

      {/* Patient List */}
      <div className="flex-1 overflow-auto space-y-3">
        {isLoading ? (
          <div className="text-center py-12">
            <Loader2 size={48} className="mx-auto mb-4 animate-spin text-primary" />
            <p className="text-muted-foreground">Loading patients...</p>
          </div>
        ) : filteredPatients.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground">
            <User size={48} className="mx-auto mb-4 opacity-50" />
            <p>{searchQuery ? 'No patients found' : t('doctor.noPatients')}</p>
          </div>
        ) : (
          filteredPatients.map((patient) => (
            <button
              key={patient.id}
              onClick={() => onSelectPatient(patient)}
              className="patient-item w-full text-left"
            >
              {/* Avatar */}
              <div className={cn(
                'w-14 h-14 rounded-full flex items-center justify-center flex-shrink-0',
                patient.flagged ? 'bg-destructive/10' : 'bg-primary/10'
              )}>
                {patient.flagged ? (
                  <AlertTriangle size={24} className="text-destructive" />
                ) : (
                  <User size={24} className="text-primary" />
                )}
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-semibold text-foreground truncate">
                    {patient.name}
                  </span>
                  <span className={getHealthBadge(patient.healthStatus)}>
                    <Heart size={12} />
                    {t(`health.${patient.healthStatus}`)}
                  </span>
                </div>
                <p className="text-sm text-muted-foreground truncate">
                  {patient.umid}
                </p>
                <div className="flex items-center gap-1 text-sm text-muted-foreground">
                  <MapPin size={14} />
                  <span className="truncate">{patient.locationKerala}</span>
                </div>
              </div>

              {/* Audio & Arrow */}
              <div className="flex items-center gap-2">
                <AudioButton 
                  text={`${patient.name}. ${patient.umid}. Location: ${patient.locationKerala}. Health status: ${t(`health.${patient.healthStatus}`)}`} 
                  size="sm" 
                />
                <ChevronRight size={20} className="text-muted-foreground" />
              </div>
            </button>
          ))
        )}
      </div>
    </div>
  );
}
