import React from 'react';
import { 
  Home, 
  FileText, 
  HelpCircle, 
  User, 
  Users, 
  Calendar, 
  BarChart3, 
  Settings,
  LucideIcon 
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { cn } from '@/lib/utils';

interface NavItem {
  id: string;
  icon: LucideIcon;
  labelKey: string;
}

const migrantNav: NavItem[] = [
  { id: 'home', icon: Home, labelKey: 'nav.home' },
  { id: 'records', icon: FileText, labelKey: 'nav.records' },
  { id: 'help', icon: HelpCircle, labelKey: 'nav.help' },
  { id: 'profile', icon: User, labelKey: 'nav.profile' },
];

const doctorNav: NavItem[] = [
  { id: 'patients', icon: Users, labelKey: 'nav.patients' },
  { id: 'appointments', icon: Calendar, labelKey: 'nav.appointments' },
  { id: 'profile', icon: User, labelKey: 'nav.profile' },
  { id: 'help', icon: HelpCircle, labelKey: 'nav.help' },
];

const adminNav: NavItem[] = [
  { id: 'overview', icon: BarChart3, labelKey: 'nav.overview' },
  { id: 'users', icon: Users, labelKey: 'nav.users' },
  { id: 'reports', icon: FileText, labelKey: 'nav.reports' },
  { id: 'settings', icon: Settings, labelKey: 'nav.settings' },
];

interface BottomNavProps {
  activeTab: string;
  onTabChange: (tab: string) => void;
}

export function BottomNav({ activeTab, onTabChange }: BottomNavProps) {
  const { role } = useAuth();
  const { t } = useLanguage();

  const navItems = role === 'migrant' ? migrantNav 
    : role === 'doctor' ? doctorNav 
    : role === 'admin' ? adminNav 
    : [];

  if (!role) return null;

  return (
    <nav className="bottom-nav" role="navigation" aria-label="Main navigation">
      {navItems.map((item) => {
        const Icon = item.icon;
        const isActive = activeTab === item.id;
        const label = t(item.labelKey);

        return (
          <div key={item.id} className="flex flex-col items-center">
            <button
              onClick={() => onTabChange(item.id)}
              className={cn('nav-item', isActive && 'active')}
              aria-current={isActive ? 'page' : undefined}
              aria-label={label}
            >
              <Icon size={24} />
              <span className="text-xs font-medium">{label}</span>
            </button>
          </div>
        );
      })}
    </nav>
  );
}
