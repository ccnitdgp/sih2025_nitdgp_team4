import React, { useState } from 'react';
import { HardHat, User, CreditCard, ArrowLeft } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';
import { AccessibleInput } from '@/components/accessibility/AccessibleInput';
import { AccessibleButton } from '@/components/accessibility/AccessibleButton';
import { Header } from '@/components/layout/Header';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { AudioButton } from '@/components/accessibility/AudioButton';

interface MigrantLoginProps {
  onBack: () => void;
  onLogin: () => void;
  onLanguageClick: () => void;
}

export function MigrantLogin({ onBack, onLogin, onLanguageClick }: MigrantLoginProps) {
  const { t } = useLanguage();
  const { login } = useAuth();
  
  const [name, setName] = useState('');
  const [umid, setUmid] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!name || !umid) {
      setError('Please enter your name and UMID');
      return;
    }

    // Simulate login
    login({
      id: `mig-${Date.now()}`,
      name,
      role: 'migrant',
      umid,
    });

    onLogin();
  };

  const pageContent = 'Migrant Worker Login. Enter your name and UMID to see your health records. Your UMID was given to you by the doctor.';

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header onLanguageClick={onLanguageClick} />

      <main className="flex-1 p-4">
        {/* Back button */}
        <button
          onClick={onBack}
          className="flex items-center gap-2 text-muted-foreground hover:text-foreground mb-4 min-h-touch"
        >
          <ArrowLeft size={20} />
          <span>{t('action.back')}</span>
        </button>

        {/* Listen to page */}
        <div className="flex justify-center mb-6">
          <ListenToPageButton pageContent={pageContent} />
        </div>

        {/* Title */}
        <div className="text-center mb-8">
          <div className="w-20 h-20 rounded-full bg-success/10 mx-auto mb-4 flex items-center justify-center">
            <HardHat size={40} className="text-success" />
          </div>
          <h1 className="text-2xl font-bold text-foreground">
            {t('action.login')}
          </h1>
          <p className="text-muted-foreground">{t('role.migrant')}</p>
        </div>

        {/* Instruction card */}
        <div className="max-w-md mx-auto mb-6 p-4 bg-info/10 rounded-xl border border-info/20">
          <div className="flex items-start gap-3">
            <CreditCard size={24} className="text-info flex-shrink-0 mt-1" />
            <div className="flex-1">
              <p className="text-foreground">
                Enter your UMID given by the doctor
              </p>
            </div>
            <AudioButton text="Enter your UMID. This is the unique ID given to you by the doctor when you first visited." size="sm" />
          </div>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="max-w-md mx-auto space-y-4">
          <AccessibleInput
            label={t('form.name')}
            hint={t('form.name.hint')}
            icon={User}
            value={name}
            onChange={setName}
            required
          />

          <AccessibleInput
            label={t('form.umid')}
            hint={t('form.umid.hint')}
            icon={CreditCard}
            value={umid}
            onChange={setUmid}
            required
            placeholder="UMID-XXXX-XXXX"
          />

          {error && (
            <p className="text-destructive text-center p-3 bg-destructive/10 rounded-lg">
              {error}
            </p>
          )}

          <div className="pt-4">
            <AccessibleButton
              type="submit"
              variant="accent"
              size="lg"
              fullWidth
              showAudio={false}
            >
              {t('action.login')}
            </AccessibleButton>
          </div>
        </form>

        {/* Help text */}
        <div className="max-w-md mx-auto mt-8 text-center">
          <p className="text-muted-foreground text-sm">
            Don't have a UMID? Visit a doctor to get registered.
          </p>
        </div>
      </main>
    </div>
  );
}
