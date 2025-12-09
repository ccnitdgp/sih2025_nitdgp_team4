import React, { useState } from 'react';
import { Stethoscope, Phone, Lock, ArrowLeft, UserPlus } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';
import { AccessibleInput } from '@/components/accessibility/AccessibleInput';
import { AccessibleButton } from '@/components/accessibility/AccessibleButton';
import { Header } from '@/components/layout/Header';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';

interface DoctorLoginProps {
  onBack: () => void;
  onLogin: () => void;
  onLanguageClick: () => void;
}

export function DoctorLogin({ onBack, onLogin, onLanguageClick }: DoctorLoginProps) {
  const { t } = useLanguage();
  const { login } = useAuth();
  
  const [isSignUp, setIsSignUp] = useState(false);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!phone || !password) {
      setError('Please fill all required fields');
      return;
    }

    if (isSignUp && !name) {
      setError('Please enter your name');
      return;
    }

    // Simulate login/signup
    login({
      id: `doc-${Date.now()}`,
      name: name || 'Dr. User',
      role: 'doctor',
      phone,
    });

    onLogin();
  };

  const pageContent = isSignUp 
    ? 'Doctor Sign Up. Enter your name, phone number, and create a password.'
    : 'Doctor Login. Enter your phone number and password to access patient records.';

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
          <div className="w-20 h-20 rounded-full bg-primary/10 mx-auto mb-4 flex items-center justify-center">
            <Stethoscope size={40} className="text-primary" />
          </div>
          <h1 className="text-2xl font-bold text-foreground">
            {isSignUp ? t('action.signup') : t('action.login')}
          </h1>
          <p className="text-muted-foreground">{t('role.doctor')}</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="max-w-md mx-auto space-y-4">
          {isSignUp && (
            <AccessibleInput
              label={t('form.name')}
              hint={t('form.name.hint')}
              icon={Stethoscope}
              value={name}
              onChange={setName}
              required
            />
          )}

          <AccessibleInput
            label={t('form.phone')}
            hint={t('form.phone.hint')}
            icon={Phone}
            type="tel"
            value={phone}
            onChange={setPhone}
            required
            showMic={false}
          />

          <AccessibleInput
            label={t('form.password')}
            hint={t('form.password.hint')}
            icon={Lock}
            type="password"
            value={password}
            onChange={setPassword}
            required
            showMic={false}
          />

          {error && (
            <p className="text-destructive text-center p-3 bg-destructive/10 rounded-lg">
              {error}
            </p>
          )}

          <div className="pt-4">
            <AccessibleButton
              type="submit"
              variant="primary"
              size="lg"
              fullWidth
              showAudio={false}
            >
              {isSignUp ? t('action.signup') : t('action.login')}
            </AccessibleButton>
          </div>

          {/* Toggle Sign Up / Login */}
          <div className="text-center pt-4">
            <button
              type="button"
              onClick={() => setIsSignUp(!isSignUp)}
              className="text-primary hover:underline flex items-center justify-center gap-2 mx-auto min-h-touch"
            >
              <UserPlus size={18} />
              {isSignUp ? 'Already have an account? Login' : 'New doctor? Sign Up'}
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}
