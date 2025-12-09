import React from 'react';
import { Globe, LogOut, HelpCircle } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { useAuth } from '@/contexts/AuthContext';
import { languages } from '@/lib/translations';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { cn } from '@/lib/utils';

interface HeaderProps {
  showLanguageSelector?: boolean;
  showLogout?: boolean;
  onLanguageClick?: () => void;
  className?: string;
}

export function Header({ 
  showLanguageSelector = true, 
  showLogout = false,
  onLanguageClick,
  className 
}: HeaderProps) {
  const { language, t } = useLanguage();
  const { user, logout } = useAuth();

  const currentLang = languages.find(l => l.code === language);

  return (
    <header className={cn(
      'sticky top-0 z-50 bg-card border-b border-border px-4 py-3',
      className
    )}>
      <div className="flex items-center justify-between max-w-4xl mx-auto">
        {/* Logo / Title */}
        <div className="flex items-center gap-2">
          <div className="w-10 h-10 rounded-full bg-primary flex items-center justify-center">
            <span className="text-primary-foreground font-bold text-lg">MH</span>
          </div>
          <div className="hidden sm:block">
            <h1 className="text-lg font-bold text-foreground leading-tight">
              {t('app.title')}
            </h1>
          </div>
        </div>

        {/* Right side actions */}
        <div className="flex items-center gap-2">
          {/* Language selector */}
          {showLanguageSelector && (
            <button
              onClick={onLanguageClick}
              className="flex items-center gap-2 px-3 py-2 rounded-lg bg-secondary hover:bg-secondary/80 transition-colors"
              aria-label="Change language"
            >
              <Globe size={18} className="text-primary" />
              <span className="text-lg">{currentLang?.flag}</span>
              <span className="hidden sm:inline text-sm font-medium">
                {currentLang?.nativeName}
              </span>
            </button>
          )}

          {/* Help button */}
          <button
            className="flex items-center justify-center w-10 h-10 rounded-lg bg-secondary hover:bg-secondary/80 transition-colors"
            aria-label={t('nav.help')}
          >
            <HelpCircle size={20} className="text-muted-foreground" />
          </button>

          {/* Logout button */}
          {showLogout && user && (
            <button
              onClick={logout}
              className="flex items-center gap-2 px-3 py-2 rounded-lg bg-destructive/10 text-destructive hover:bg-destructive/20 transition-colors"
              aria-label={t('nav.logout')}
            >
              <LogOut size={18} />
              <span className="hidden sm:inline text-sm font-medium">
                {t('nav.logout')}
              </span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
