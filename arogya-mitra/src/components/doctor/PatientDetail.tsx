import React, { useState } from 'react';
import { 
  ArrowLeft, 
  User, 
  MapPin, 
  Home, 
  Briefcase, 
  Heart,
  Calendar,
  Plus,
  AlertTriangle,
  Flag,
  Video
} from 'lucide-react';
import { Patient, Appointment } from './PatientList';
import { useLanguage } from '@/contexts/LanguageContext';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { AccessibleButton } from '@/components/accessibility/AccessibleButton';
import { AddAppointmentForm } from './AddAppointmentForm';
import { cn } from '@/lib/utils';

interface PatientDetailProps {
  patient: Patient;
  onBack: () => void;
}

export function PatientDetail({ patient, onBack }: PatientDetailProps) {
  const { t } = useLanguage();
  const [showAddAppointment, setShowAddAppointment] = useState(false);
  const [isFlagged, setIsFlagged] = useState(patient.flagged || false);
  const [appointments, setAppointments] = useState<Appointment[]>(patient.appointments);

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

  const handleFlag = () => {
    setIsFlagged(!isFlagged);
    // In real app, this would trigger notification to admin
  };

  const handleAddAppointment = (appointment: Omit<Appointment, 'id'>) => {
    const newAppointment: Appointment = {
      ...appointment,
      id: `apt-${Date.now()}`,
    };
    setAppointments([newAppointment, ...appointments]);
    setShowAddAppointment(false);
  };

  const pageContent = `Patient ${patient.name}. UMID: ${patient.umid}. Location: ${patient.locationKerala}. Health status: ${t(`health.${patient.healthStatus}`)}. ${appointments.length} appointments recorded.`;

  if (showAddAppointment) {
    return (
      <AddAppointmentForm
        patientName={patient.name}
        onBack={() => setShowAddAppointment(false)}
        onSave={handleAddAppointment}
      />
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

      {/* Patient Header Card */}
      <div className="card-accessible mb-6">
        <div className="flex items-start gap-4">
          <div className={cn(
            'w-16 h-16 rounded-full flex items-center justify-center flex-shrink-0',
            isFlagged ? 'bg-destructive/10' : 'bg-primary/10'
          )}>
            {isFlagged ? (
              <AlertTriangle size={28} className="text-destructive" />
            ) : (
              <User size={28} className="text-primary" />
            )}
          </div>

          <div className="flex-1">
            <div className="flex items-center gap-2 mb-1">
              <h2 className="text-xl font-bold">{patient.name}</h2>
              <AudioButton text={patient.name} size="sm" />
            </div>
            <p className="text-muted-foreground font-mono">{patient.umid}</p>
            <div className="mt-2">
              <span className={getHealthBadge(patient.healthStatus)}>
                <Heart size={14} />
                {t(`health.${patient.healthStatus}`)}
              </span>
            </div>
          </div>
        </div>

        {/* Info Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-6">
          <div className="flex items-start gap-3">
            <Briefcase size={20} className="text-primary mt-0.5" />
            <div>
              <p className="text-sm text-muted-foreground">{t('form.workType')}</p>
              <p className="font-medium">{t(`work.${patient.workType}`)}</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <MapPin size={20} className="text-primary mt-0.5" />
            <div>
              <p className="text-sm text-muted-foreground">{t('form.locationKerala')}</p>
              <p className="font-medium">{patient.locationKerala}</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Home size={20} className="text-primary mt-0.5" />
            <div>
              <p className="text-sm text-muted-foreground">{t('form.nativePlace')}</p>
              <p className="font-medium">{patient.nativePlace}</p>
            </div>
          </div>
        </div>

        {/* Current Symptoms */}
        {patient.symptoms && (
          <div className="mt-4 p-3 bg-warning/10 rounded-lg border border-warning/20">
            <div className="flex items-center gap-2 mb-1">
              <AlertTriangle size={16} className="text-warning" />
              <span className="font-medium text-warning">{t('form.symptoms')}</span>
              <AudioButton text={patient.symptoms} size="sm" />
            </div>
            <p className="text-foreground">{patient.symptoms}</p>
          </div>
        )}
      </div>

      {/* Action Buttons */}
      <div className="flex flex-wrap gap-3 mb-6">
        <AccessibleButton
          onClick={() => setShowAddAppointment(true)}
          icon={Plus}
          variant="accent"
        >
          {t('doctor.addAppointment')}
        </AccessibleButton>

        <AccessibleButton
          onClick={handleFlag}
          icon={Flag}
          variant={isFlagged ? 'primary' : 'outline'}
        >
          {t('doctor.flagPatient')}
        </AccessibleButton>

        <AccessibleButton
          icon={Video}
          variant="secondary"
        >
          {t('action.call')}
        </AccessibleButton>
      </div>

      {/* Appointments List */}
      <div>
        <div className="flex items-center gap-2 mb-4">
          <Calendar size={20} className="text-primary" />
          <h3 className="text-lg font-bold">{t('migrant.appointments')}</h3>
          <AudioButton text={`${appointments.length} appointments`} size="sm" />
        </div>

        {appointments.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <Calendar size={40} className="mx-auto mb-3 opacity-50" />
            <p>{t('migrant.noAppointments')}</p>
          </div>
        ) : (
          <div className="space-y-3">
            {appointments.map((apt) => (
              <div key={apt.id} className="card-accessible">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-semibold text-primary">{apt.date}</span>
                  <AudioButton 
                    text={`Appointment on ${apt.date}. Diagnosis: ${apt.diagnosis}. Medicines: ${apt.medicines}`} 
                    size="sm" 
                  />
                </div>
                <div className="space-y-2 text-sm">
                  <p><strong>{t('doctor.diagnosis')}:</strong> {apt.diagnosis}</p>
                  <p><strong>{t('doctor.medicines')}:</strong> {apt.medicines}</p>
                  {apt.observations && (
                    <p><strong>{t('doctor.observations')}:</strong> {apt.observations}</p>
                  )}
                  {apt.followUp && (
                    <p className="text-primary"><strong>{t('doctor.followUp')}:</strong> {apt.followUp}</p>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
