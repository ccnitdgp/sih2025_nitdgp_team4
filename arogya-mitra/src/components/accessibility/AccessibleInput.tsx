import React, { useState, useId } from 'react';
import { LucideIcon } from 'lucide-react';
import { AudioButton } from './AudioButton';
import { MicButton } from './MicButton';
import { cn } from '@/lib/utils';

interface AccessibleInputProps {
  label: string;
  hint?: string;
  icon?: LucideIcon;
  value: string;
  onChange: (value: string) => void;
  type?: 'text' | 'tel' | 'password' | 'number';
  placeholder?: string;
  required?: boolean;
  disabled?: boolean;
  error?: string;
  className?: string;
  showMic?: boolean;
  showAudio?: boolean;
  multiline?: boolean;
  rows?: number;
}

export function AccessibleInput({
  label,
  hint,
  icon: Icon,
  value,
  onChange,
  type = 'text',
  placeholder,
  required = false,
  disabled = false,
  error,
  className,
  showMic = true,
  showAudio = true,
  multiline = false,
  rows = 3,
}: AccessibleInputProps) {
  const id = useId();
  const [isFocused, setIsFocused] = useState(false);

  const audioText = hint ? `${label}. ${hint}` : label;

  const handleMicTranscript = (text: string) => {
    onChange(value ? `${value} ${text}` : text);
  };

  return (
    <div className={cn('input-group', className)}>
      {/* Label with audio button */}
      <div className="flex items-center gap-2">
        <label htmlFor={id} className="input-label flex-1">
          {Icon && <Icon size={20} className="text-primary" />}
          <span>{label}</span>
          {required && <span className="text-destructive">*</span>}
        </label>
        {showAudio && <AudioButton text={audioText} size="sm" />}
      </div>

      {/* Input wrapper with mic button */}
      <div
        className={cn(
          'input-wrapper',
          isFocused && 'border-primary ring-2 ring-primary/20',
          error && 'border-destructive',
          disabled && 'opacity-50 cursor-not-allowed'
        )}
      >
        {multiline ? (
          <textarea
            id={id}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            required={required}
            disabled={disabled}
            rows={rows}
            onFocus={() => setIsFocused(true)}
            onBlur={() => setIsFocused(false)}
            className="input-field resize-none"
            aria-describedby={error ? `${id}-error` : undefined}
            aria-invalid={!!error}
          />
        ) : (
          <input
            id={id}
            type={type}
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder={placeholder}
            required={required}
            disabled={disabled}
            onFocus={() => setIsFocused(true)}
            onBlur={() => setIsFocused(false)}
            className="input-field"
            aria-describedby={error ? `${id}-error` : undefined}
            aria-invalid={!!error}
          />
        )}
        {showMic && !disabled && (
          <MicButton onTranscript={handleMicTranscript} size="md" />
        )}
      </div>

      {/* Error message */}
      {error && (
        <p id={`${id}-error`} className="text-destructive text-sm mt-1" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
