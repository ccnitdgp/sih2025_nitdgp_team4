import React, { useEffect } from 'react';
import { Mic, MicOff, Square } from 'lucide-react';
import { useSpeechToText } from '@/hooks/useSpeech';
import { cn } from '@/lib/utils';

interface MicButtonProps {
  onTranscript: (text: string) => void;
  className?: string;
  size?: 'sm' | 'md' | 'lg';
  label?: string;
}

export function MicButton({ onTranscript, className, size = 'md', label }: MicButtonProps) {
  const { isListening, transcript, error, startListening, stopListening } = useSpeechToText();

  useEffect(() => {
    if (transcript && !isListening) {
      onTranscript(transcript);
    }
  }, [transcript, isListening, onTranscript]);

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (isListening) {
      stopListening();
    } else {
      startListening();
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

  if (error) {
    return (
      <button
        type="button"
        disabled
        aria-label="Speech recognition not available"
        className={cn('mic-btn opacity-50 cursor-not-allowed', sizeClasses[size], className)}
      >
        <MicOff size={iconSizes[size]} />
      </button>
    );
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      aria-label={label || (isListening ? 'Stop recording' : 'Start voice input')}
      className={cn(
        'mic-btn',
        sizeClasses[size],
        isListening && 'recording pulse-ring',
        className
      )}
    >
      {isListening ? (
        <Square size={iconSizes[size]} className="fill-current" />
      ) : (
        <Mic size={iconSizes[size]} />
      )}
    </button>
  );
}
