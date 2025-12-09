import React, { useState } from 'react';
import { ArrowLeft, Calendar, Stethoscope, FileText, Pill, FlaskConical } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { AccessibleInput } from '@/components/accessibility/AccessibleInput';
import { AccessibleButton } from '@/components/accessibility/AccessibleButton';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { Appointment } from './PatientList';

interface AddAppointmentFormProps {
  patientName: string;
  onBack: () => void;
  onSave: (appointment: Omit<Appointment, 'id'>) => void;
}

export function AddAppointmentForm({ patientName, onBack, onSave }: AddAppointmentFormProps) {
  const { t } = useLanguage();
  
  const [formData, setFormData] = useState({
    date: new Date().toISOString().split('T')[0],
    diagnosis: '',
    observations: '',
    medicines: '',
    followUp: '',
    labTests: '',
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSave(formData);
  };

  const updateField = (field: string) => (value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const pageContent = `Add appointment for ${patientName}. Fill in the visit details including diagnosis, observations, prescribed medicines, and follow-up date.`;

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
        <h2 className="text-2xl font-bold">{t('doctor.addAppointment')}</h2>
        <AudioButton text={t('doctor.addAppointment')} />
      </div>

      <p className="text-muted-foreground mb-6">
        Patient: <strong className="text-foreground">{patientName}</strong>
      </p>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-5">
        <div className="input-group">
          <div className="flex items-center gap-2">
            <label className="input-label">
              <Calendar size={20} className="text-primary" />
              <span>Visit Date</span>
            </label>
            <AudioButton text="Select the date of this visit" size="sm" />
          </div>
          <input
            type="date"
            value={formData.date}
            onChange={(e) => updateField('date')(e.target.value)}
            className="input-wrapper input-field"
            required
          />
        </div>

        <AccessibleInput
          label={t('doctor.diagnosis')}
          hint={t('doctor.diagnosis.hint')}
          icon={Stethoscope}
          value={formData.diagnosis}
          onChange={updateField('diagnosis')}
          required
          multiline
          rows={2}
        />

        <AccessibleInput
          label={t('doctor.observations')}
          hint={t('doctor.observations.hint')}
          icon={FileText}
          value={formData.observations}
          onChange={updateField('observations')}
          multiline
          rows={2}
        />

        <AccessibleInput
          label={t('doctor.medicines')}
          hint={t('doctor.medicines.hint')}
          icon={Pill}
          value={formData.medicines}
          onChange={updateField('medicines')}
          required
          multiline
          rows={3}
          placeholder="Medicine name, dosage, duration..."
        />

        <div className="input-group">
          <div className="flex items-center gap-2">
            <label className="input-label">
              <Calendar size={20} className="text-primary" />
              <span>{t('doctor.followUp')}</span>
            </label>
            <AudioButton text="Select the follow-up date if needed" size="sm" />
          </div>
          <input
            type="date"
            value={formData.followUp}
            onChange={(e) => updateField('followUp')(e.target.value)}
            className="input-wrapper input-field"
          />
        </div>

        <AccessibleInput
          label={t('doctor.labTests')}
          icon={FlaskConical}
          value={formData.labTests}
          onChange={updateField('labTests')}
          placeholder="Any lab tests recommended..."
        />

        <div className="pt-4">
          <AccessibleButton
            type="submit"
            variant="accent"
            size="lg"
            fullWidth
          >
            {t('action.save')}
          </AccessibleButton>
        </div>
      </form>
    </div>
  );
}
