import React from 'react';
import { ChevronDown, LucideIcon } from 'lucide-react';
import { AudioButton } from './AudioButton';
import { cn } from '@/lib/utils';

interface Option {
  value: string;
  label: string;
  icon?: LucideIcon;
}

interface AccessibleSelectProps {
  label: string;
  hint?: string;
  options: Option[];
  value: string;
  onChange: (value: string) => void;
  icon?: LucideIcon;
  required?: boolean;
  disabled?: boolean;
  error?: string;
  className?: string;
  showAudio?: boolean;
}

export function AccessibleSelect({
  label,
  hint,
  options,
  value,
  onChange,
  icon: Icon,
  required = false,
  disabled = false,
  error,
  className,
  showAudio = true,
}: AccessibleSelectProps) {
  const audioText = hint ? `${label}. ${hint}` : label;

  return (
    <div className={cn('input-group', className)}>
      {/* Label with audio button */}
      <div className="flex items-center gap-2">
        <label className="input-label flex-1">
          {Icon && <Icon size={20} className="text-primary" />}
          <span>{label}</span>
          {required && <span className="text-destructive">*</span>}
        </label>
        {showAudio && <AudioButton text={audioText} size="sm" />}
      </div>

      {/* Select wrapper */}
      <div
        className={cn(
          'input-wrapper relative',
          error && 'border-destructive',
          disabled && 'opacity-50 cursor-not-allowed'
        )}
      >
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          required={required}
          disabled={disabled}
          className="input-field appearance-none pr-10 cursor-pointer"
          aria-invalid={!!error}
        >
          <option value="">Select...</option>
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        <ChevronDown 
          size={20} 
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground pointer-events-none" 
        />
      </div>

      {/* Error message */}
      {error && (
        <p className="text-destructive text-sm mt-1" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
