import React from 'react';
import { Volume2, Check } from 'lucide-react';
import { useLanguage } from '@/contexts/LanguageContext';
import { languages, Language } from '@/lib/translations';
import { useTextToSpeech } from '@/hooks/useSpeech';
import { cn } from '@/lib/utils';

interface LanguageSelectorProps {
  onComplete: () => void;
}

export function LanguageSelector({ onComplete }: LanguageSelectorProps) {
  const { language, setLanguage, t } = useLanguage();
  const { speak } = useTextToSpeech();

  const handleSelect = (lang: Language) => {
    setLanguage(lang);
  };

  const handleSpeak = (e: React.MouseEvent, langName: string) => {
    e.stopPropagation();
    speak(langName);
  };

  return (
    <main className="min-h-screen bg-background p-4 flex flex-col">
      {/* Header */}
      <div className="text-center mb-8 pt-8">
        <div className="w-20 h-20 rounded-full bg-primary mx-auto mb-4 flex items-center justify-center">
          <span className="text-primary-foreground font-bold text-3xl">MH</span>
        </div>
        <h1 className="text-2xl font-bold text-foreground mb-2">
          {t('lang.select')}
        </h1>
        <p className="text-muted-foreground flex items-center justify-center gap-2">
          <Volume2 size={18} className="text-accent" />
          {t('lang.tap.audio')}
        </p>
      </div>

      {/* Language Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 max-w-lg mx-auto w-full flex-1">
        {languages.map((lang) => {
          const isSelected = language === lang.code;

          return (
            <button
              key={lang.code}
              onClick={() => handleSelect(lang.code)}
              className={cn(
                'lang-btn relative',
                isSelected && 'selected'
              )}
              aria-pressed={isSelected}
            >
              {/* Selection indicator */}
              {isSelected && (
                <div className="absolute top-2 right-2 w-6 h-6 rounded-full bg-primary flex items-center justify-center">
                  <Check size={14} className="text-primary-foreground" />
                </div>
              )}

              {/* Flag */}
              <span className="text-4xl">{lang.flag}</span>

              {/* Language name */}
              <span className="text-lg font-semibold text-foreground">
                {lang.nativeName}
              </span>
              <span className="text-sm text-muted-foreground">
                {lang.name}
              </span>

              {/* Audio button */}
              <button
                type="button"
                onClick={(e) => handleSpeak(e, lang.nativeName)}
                className="audio-btn mt-2"
                aria-label={`Listen: ${lang.name}`}
              >
                <Volume2 size={18} />
              </button>
            </button>
          );
        })}
      </div>

      {/* Continue Button */}
      <div className="mt-8 max-w-lg mx-auto w-full">
        <button
          onClick={onComplete}
          className="btn-accent w-full text-xl"
        >
          {t('action.next')} →
        </button>
      </div>
    </main>
  );
}
