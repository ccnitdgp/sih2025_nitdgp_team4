import React, { useState } from 'react';
import { 
  Heart, 
  Calendar, 
  Video, 
  Volume2, 
  User, 
  MapPin, 
  Briefcase,
  Lightbulb,
  ChevronRight,
  Stethoscope
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { Header } from '@/components/layout/Header';
import { BottomNav } from '@/components/layout/BottomNav';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { AccessibleButton } from '@/components/accessibility/AccessibleButton';
import { cn } from '@/lib/utils';

interface MigrantDashboardProps {
  onLanguageClick: () => void;
}

// Mock data
const mockProfile = {
  name: 'Rajesh Kumar',
  umid: 'UMID-2024-0001',
  workType: 'Construction',
  locationKerala: 'Kochi, Ernakulam',
  nativePlace: 'Patna, Bihar',
  healthStatus: 'minor' as const,
};

const mockAppointments = [
  {
    id: '1',
    date: '2024-01-15',
    doctorName: 'Dr. Priya Sharma',
    diagnosis: 'Common cold',
    medicines: 'Paracetamol 500mg twice daily, Cough syrup',
    followUp: '2024-01-20',
  },
  {
    id: '2',
    date: '2024-01-05',
    doctorName: 'Dr. Anil Kumar',
    diagnosis: 'Fever and headache',
    medicines: 'Paracetamol 500mg, Rest recommended',
  },
];

const mockDoctors = [
  { id: '1', name: 'Dr. Priya Sharma', specialty: 'General Medicine' },
  { id: '2', name: 'Dr. Anil Kumar', specialty: 'General Medicine' },
  { id: '3', name: 'Dr. Meena Das', specialty: 'General Medicine' },
];

const recommendations = [
  'Drink 8 glasses of water daily',
  'Take medicines on time',
  'Rest well and sleep 7-8 hours',
  'Eat healthy food with vegetables',
];

export function MigrantDashboard({ onLanguageClick }: MigrantDashboardProps) {
  const { user } = useAuth();
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState('home');
  const [showVideoCall, setShowVideoCall] = useState(false);

  const getHealthColor = (status: string) => {
    switch (status) {
      case 'healthy': return 'text-success bg-success/10';
      case 'minor': return 'text-warning bg-warning/10';
      case 'serious': return 'text-destructive bg-destructive/10';
      default: return 'text-muted-foreground bg-muted';
    }
  };

  const healthSummary = `Your health status is ${t(`health.${mockProfile.healthStatus}`)}. You have ${mockAppointments.length} doctor visits recorded. ${recommendations[0]}.`;

  return (
    <div className="min-h-screen bg-background flex flex-col pb-20">
      <Header 
        showLanguageSelector 
        showLogout 
        onLanguageClick={onLanguageClick}
      />

      <main className="flex-1 p-4 max-w-2xl mx-auto w-full">
        {/* Listen to page */}
        <div className="flex justify-center mb-4">
          <ListenToPageButton pageContent={healthSummary} />
        </div>

        {/* Welcome Card */}
        <div className="card-accessible mb-6">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-full bg-success/10 flex items-center justify-center">
              <User size={28} className="text-success" />
            </div>
            <div className="flex-1">
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-bold">{t('migrant.welcome')}, {mockProfile.name}!</h2>
                <AudioButton text={`${t('migrant.welcome')} ${mockProfile.name}`} size="sm" />
              </div>
              <p className="text-muted-foreground font-mono text-sm">{mockProfile.umid}</p>
            </div>
          </div>

          {/* Quick Info */}
          <div className="grid grid-cols-2 gap-3 mt-4">
            <div className="flex items-center gap-2 text-sm">
              <Briefcase size={16} className="text-primary" />
              <span>{mockProfile.workType}</span>
            </div>
            <div className="flex items-center gap-2 text-sm">
              <MapPin size={16} className="text-primary" />
              <span>{mockProfile.locationKerala}</span>
            </div>
          </div>

          {/* Health Status */}
          <div className="mt-4 flex items-center justify-between">
            <div className={cn('flex items-center gap-2 px-4 py-2 rounded-full', getHealthColor(mockProfile.healthStatus))}>
              <Heart size={18} />
              <span className="font-medium">{t(`health.${mockProfile.healthStatus}`)}</span>
            </div>
            <AudioButton 
              text={`Your health status is ${t(`health.${mockProfile.healthStatus}`)}`} 
            />
          </div>
        </div>

        {/* Listen to Summary Button */}
        <button
          className="w-full flex items-center justify-center gap-3 p-4 mb-6 rounded-xl bg-primary text-primary-foreground hover:brightness-110 transition-all"
          onClick={() => {
            if ('speechSynthesis' in window) {
              const utterance = new SpeechSynthesisUtterance(healthSummary);
              window.speechSynthesis.speak(utterance);
            }
          }}
        >
          <Volume2 size={24} />
          <span className="text-lg font-semibold">{t('migrant.listenSummary')}</span>
        </button>

        {/* Video Call Button */}
        <AccessibleButton
          onClick={() => setShowVideoCall(true)}
          icon={Video}
          variant="accent"
          size="lg"
          fullWidth
          className="mb-6"
        >
          {t('migrant.videoCall')}
        </AccessibleButton>

        {/* Recommendations */}
        <div className="card-accessible mb-6">
          <div className="flex items-center gap-2 mb-4">
            <Lightbulb size={20} className="text-warning" />
            <h3 className="text-lg font-bold">{t('migrant.recommendations')}</h3>
            <AudioButton text={recommendations.join('. ')} size="sm" />
          </div>
          <ul className="space-y-2">
            {recommendations.map((rec, index) => (
              <li key={index} className="flex items-start gap-3 p-2 bg-warning/5 rounded-lg">
                <span className="w-6 h-6 rounded-full bg-warning/20 text-warning flex items-center justify-center text-sm font-bold flex-shrink-0">
                  {index + 1}
                </span>
                <span className="flex-1">{rec}</span>
                <AudioButton text={rec} size="sm" />
              </li>
            ))}
          </ul>
        </div>

        {/* Recent Appointments */}
        <div>
          <div className="flex items-center gap-2 mb-4">
            <Calendar size={20} className="text-primary" />
            <h3 className="text-lg font-bold">{t('migrant.appointments')}</h3>
            <AudioButton text={`${mockAppointments.length} doctor visits`} size="sm" />
          </div>

          <div className="space-y-3">
            {mockAppointments.map((apt) => (
              <div key={apt.id} className="card-accessible">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-semibold text-primary">{apt.date}</span>
                  <AudioButton 
                    text={`Visit on ${apt.date} with ${apt.doctorName}. Diagnosis: ${apt.diagnosis}. Medicines: ${apt.medicines}`} 
                    size="sm" 
                  />
                </div>
                <p className="text-muted-foreground text-sm mb-2">{apt.doctorName}</p>
                <p className="font-medium mb-1">{apt.diagnosis}</p>
                <p className="text-sm text-muted-foreground">
                  <strong>Medicines:</strong> {apt.medicines}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Video Call Modal */}
        {showVideoCall && (
          <div className="fixed inset-0 bg-background/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="card-accessible max-w-md w-full animate-fade-in">
              <h3 className="text-xl font-bold mb-4 flex items-center gap-2">
                <Video size={24} className="text-primary" />
                {t('migrant.selectDoctor')}
                <AudioButton text={t('migrant.selectDoctor')} size="sm" />
              </h3>
              
              <div className="space-y-3 mb-6">
                {mockDoctors.map((doc) => (
                  <button
                    key={doc.id}
                    className="w-full flex items-center gap-4 p-4 rounded-xl border-2 border-border hover:border-primary transition-colors"
                  >
                    <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center">
                      <Stethoscope size={24} className="text-primary" />
                    </div>
                    <div className="flex-1 text-left">
                      <p className="font-semibold">{doc.name}</p>
                      <p className="text-sm text-muted-foreground">{doc.specialty}</p>
                    </div>
                    <ChevronRight size={20} className="text-muted-foreground" />
                  </button>
                ))}
              </div>

              <AccessibleButton
                onClick={() => setShowVideoCall(false)}
                variant="secondary"
                fullWidth
              >
                {t('action.cancel')}
              </AccessibleButton>
            </div>
          </div>
        )}
      </main>

      <BottomNav activeTab={activeTab} onTabChange={setActiveTab} />
    </div>
  );
}
