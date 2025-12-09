import React from 'react';
import { LucideIcon } from 'lucide-react';
import { AudioButton } from './AudioButton';
import { cn } from '@/lib/utils';

interface AccessibleButtonProps {
  children: React.ReactNode;
  onClick?: () => void;
  icon?: LucideIcon;
  variant?: 'primary' | 'accent' | 'secondary' | 'outline';
  size?: 'sm' | 'md' | 'lg';
  audioText?: string;
  showAudio?: boolean;
  disabled?: boolean;
  type?: 'button' | 'submit';
  className?: string;
  fullWidth?: boolean;
}

export function AccessibleButton({
  children,
  onClick,
  icon: Icon,
  variant = 'primary',
  size = 'md',
  audioText,
  showAudio = true,
  disabled = false,
  type = 'button',
  className,
  fullWidth = false,
}: AccessibleButtonProps) {
  const variantClasses = {
    primary: 'btn-primary',
    accent: 'btn-accent',
    secondary: 'btn-secondary',
    outline: 'btn-outline',
  };

  const sizeClasses = {
    sm: 'px-4 py-2 text-base min-h-[44px]',
    md: 'px-6 py-3 text-lg min-h-[52px]',
    lg: 'px-8 py-4 text-xl min-h-[60px]',
  };

  const text = typeof children === 'string' ? children : (audioText || '');

  return (
    <div className={cn('flex items-center gap-2', fullWidth && 'w-full', className)}>
      <button
        type={type}
        onClick={onClick}
        disabled={disabled}
        className={cn(
          variantClasses[variant],
          sizeClasses[size],
          fullWidth && 'flex-1',
          disabled && 'opacity-50 cursor-not-allowed'
        )}
      >
        {Icon && <Icon size={size === 'lg' ? 28 : size === 'md' ? 24 : 20} />}
        <span>{children}</span>
      </button>
      {showAudio && text && (
        <AudioButton 
          text={text} 
          size={size === 'lg' ? 'lg' : size === 'md' ? 'md' : 'sm'} 
        />
      )}
    </div>
  );
}
