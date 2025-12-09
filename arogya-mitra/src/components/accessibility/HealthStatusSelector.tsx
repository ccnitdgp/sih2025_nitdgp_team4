import React from 'react';
import { Heart, AlertCircle, AlertTriangle } from 'lucide-react';
import { AudioButton } from './AudioButton';
import { useLanguage } from '@/contexts/LanguageContext';
import { cn } from '@/lib/utils';

type HealthStatus = 'healthy' | 'minor' | 'serious' | '';

interface HealthStatusSelectorProps {
  value: HealthStatus;
  onChange: (value: HealthStatus) => void;
  className?: string;
}

export function HealthStatusSelector({ value, onChange, className }: HealthStatusSelectorProps) {
  const { t } = useLanguage();

  const options: { value: HealthStatus; label: string; icon: typeof Heart; color: string }[] = [
    { value: 'healthy', label: t('health.healthy'), icon: Heart, color: 'text-success bg-success/10 border-success' },
    { value: 'minor', label: t('health.minor'), icon: AlertCircle, color: 'text-warning bg-warning/10 border-warning' },
    { value: 'serious', label: t('health.serious'), icon: AlertTriangle, color: 'text-destructive bg-destructive/10 border-destructive' },
  ];

  return (
    <div className={cn('input-group', className)}>
      <div className="flex items-center gap-2 mb-3">
        <label className="input-label">
          <Heart size={20} className="text-primary" />
          <span>{t('form.healthStatus')}</span>
        </label>
        <AudioButton text={t('form.healthStatus')} size="sm" />
      </div>

      <div className="grid grid-cols-3 gap-3">
        {options.map((option) => {
          const Icon = option.icon;
          const isSelected = value === option.value;

          return (
            <button
              key={option.value}
              type="button"
              onClick={() => onChange(option.value)}
              className={cn(
                'flex flex-col items-center gap-2 p-4 rounded-xl border-2 transition-all duration-200',
                'min-h-[80px] hover:scale-[1.02] active:scale-[0.98]',
                isSelected ? option.color : 'border-border bg-card hover:border-primary/50'
              )}
              aria-pressed={isSelected}
            >
              <Icon size={28} className={isSelected ? '' : 'text-muted-foreground'} />
              <span className={cn('text-sm font-medium', !isSelected && 'text-muted-foreground')}>
                {option.label}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
