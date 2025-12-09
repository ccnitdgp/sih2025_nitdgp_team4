import React from 'react';
import { HardHat, Stethoscope, Shield, Volume2 } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useAuth, UserRole } from '@/contexts/AuthContext';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { Header } from '@/components/layout/Header';

interface RoleSelectorProps {
  onRoleSelect: (role: UserRole) => void;
  onLanguageClick: () => void;
}

export function RoleSelector({ onRoleSelect, onLanguageClick }: RoleSelectorProps) {
  const { t } = useLanguage();
  const { setRole } = useAuth();

  const roles: { role: UserRole; icon: typeof HardHat; labelKey: string; descKey: string; color: string }[] = [
    { 
      role: 'migrant', 
      icon: HardHat, 
      labelKey: 'role.migrant', 
      descKey: 'role.migrant.desc',
      color: 'bg-success/10 text-success border-success/30'
    },
    { 
      role: 'doctor', 
      icon: Stethoscope, 
      labelKey: 'role.doctor', 
      descKey: 'role.doctor.desc',
      color: 'bg-primary/10 text-primary border-primary/30'
    },
    { 
      role: 'admin', 
      icon: Shield, 
      labelKey: 'role.admin', 
      descKey: 'role.admin.desc',
      color: 'bg-info/10 text-info border-info/30'
    },
  ];

  const handleSelect = (role: UserRole) => {
    setRole(role);
    onRoleSelect(role);
  };

  const pageContent = `${t('role.select')}. ${roles.map(r => `${t(r.labelKey)}: ${t(r.descKey)}`).join('. ')}`;

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <Header onLanguageClick={onLanguageClick} />

      <main className="flex-1 p-4 flex flex-col">
        {/* Listen to page button */}
        <div className="flex justify-center mb-6">
          <ListenToPageButton pageContent={pageContent} />
        </div>

        {/* Title */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-foreground mb-2 flex items-center justify-center gap-3">
            {t('role.select')}
            <AudioButton text={t('role.select')} size="md" />
          </h1>
        </div>

        {/* Role Cards */}
        <div className="flex flex-col gap-4 max-w-md mx-auto w-full">
          {roles.map((roleItem) => {
            const Icon = roleItem.icon;
            const label = t(roleItem.labelKey);
            const desc = t(roleItem.descKey);

            return (
              <button
                key={roleItem.role}
                onClick={() => handleSelect(roleItem.role)}
                className="role-card flex-row justify-start p-6"
              >
                {/* Icon */}
                <div className={`w-16 h-16 rounded-2xl flex items-center justify-center ${roleItem.color}`}>
                  <Icon size={32} />
                </div>

                {/* Text */}
                <div className="flex-1 text-left ml-4">
                  <h2 className="text-xl font-bold text-foreground">{label}</h2>
                  <p className="text-muted-foreground">{desc}</p>
                </div>

                {/* Audio button */}
                <AudioButton text={`${label}. ${desc}`} size="lg" />
              </button>
            );
          })}
        </div>
      </main>
    </div>
  );
}
