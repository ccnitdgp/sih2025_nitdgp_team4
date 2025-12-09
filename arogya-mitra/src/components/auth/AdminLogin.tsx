import React, { useState } from 'react';
import { Shield, User, Lock, ArrowLeft } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';
import { AccessibleInput } from '@/components/accessibility/AccessibleInput';
import { AccessibleButton } from '@/components/accessibility/AccessibleButton';
import { Header } from '@/components/layout/Header';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';

interface AdminLoginProps {
  onBack: () => void;
  onLogin: () => void;
  onLanguageClick: () => void;
}

export function AdminLogin({ onBack, onLogin, onLanguageClick }: AdminLoginProps) {
  const { t } = useLanguage();
  const { login } = useAuth();
  
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (!username || !password) {
      setError('Please fill all fields');
      return;
    }

    login({
      id: `admin-${Date.now()}`,
      name: username,
      role: 'admin',
    });

    onLogin();
  };

  const pageContent = 'Admin Login. Enter your username and password to access the system overview.';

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
          <div className="w-20 h-20 rounded-full bg-info/10 mx-auto mb-4 flex items-center justify-center">
            <Shield size={40} className="text-info" />
          </div>
          <h1 className="text-2xl font-bold text-foreground">
            {t('action.login')}
          </h1>
          <p className="text-muted-foreground">{t('role.admin')}</p>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="max-w-md mx-auto space-y-4">
          <AccessibleInput
            label="Username"
            hint="Enter your admin username"
            icon={User}
            value={username}
            onChange={setUsername}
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
              {t('action.login')}
            </AccessibleButton>
          </div>
        </form>
      </main>
    </div>
  );
}
