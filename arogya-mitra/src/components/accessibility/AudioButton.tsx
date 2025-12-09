import React from 'react';
import { Volume2, VolumeX } from 'lucide-react';
import { useTextToSpeech } from '@/hooks/useSpeech';
import { cn } from '@/lib/utils';

interface AudioButtonProps {
  text: string;
  className?: string;
  size?: 'sm' | 'md' | 'lg';
  label?: string;
}

export function AudioButton({ text, className, size = 'md', label }: AudioButtonProps) {
  const { speak, stop, isSpeaking } = useTextToSpeech();

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (isSpeaking) {
      stop();
    } else {
      speak(text);
    }
  };

  const sizeClasses = {
    sm: 'w-8 h-8',
    md: 'w-10 h-10',
    lg: 'w-12 h-12',
  };

  const iconSizes = {
    sm: 16,
    md: 20,
    lg: 24,
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      aria-label={label || `Listen: ${text}`}
      className={cn(
        'audio-btn flex-shrink-0',
        sizeClasses[size],
        isSpeaking && 'bg-accent/30 animate-pulse',
        className
      )}
    >
      {isSpeaking ? (
        <VolumeX size={iconSizes[size]} />
      ) : (
        <Volume2 size={iconSizes[size]} />
      )}
    </button>
  );
}
