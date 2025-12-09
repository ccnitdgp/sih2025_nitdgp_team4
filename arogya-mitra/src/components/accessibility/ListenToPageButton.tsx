import React from 'react';
import { Volume2 } from 'lucide-react';
import { useTextToSpeech } from '@/hooks/useSpeech';
import { useLanguage } from '@/contexts/LanguageContext';
import { cn } from '@/lib/utils';

interface ListenToPageButtonProps {
  pageContent: string;
  className?: string;
}

export function ListenToPageButton({ pageContent, className }: ListenToPageButtonProps) {
  const { speak, stop, isSpeaking } = useTextToSpeech();
  const { t } = useLanguage();

  const handleClick = () => {
    if (isSpeaking) {
      stop();
    } else {
      speak(pageContent);
    }
  };

  return (
    <button
      onClick={handleClick}
      className={cn(
        'flex items-center gap-2 px-4 py-2 rounded-full',
        'bg-accent text-accent-foreground font-medium',
        'hover:brightness-110 active:scale-[0.98] transition-all duration-200',
        isSpeaking && 'animate-pulse',
        className
      )}
      aria-label={t('action.listenPage')}
    >
      <Volume2 size={20} />
      <span className="text-sm">{t('action.listenPage')}</span>
    </button>
  );
}
