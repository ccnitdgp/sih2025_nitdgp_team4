import React, { useState } from 'react';
import { 
  Users, 
  Stethoscope, 
  FileText, 
  AlertTriangle, 
  MapPin,
  TrendingUp,
  Activity,
  Bell
} from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { Header } from '@/components/layout/Header';
import { BottomNav } from '@/components/layout/BottomNav';
import { AudioButton } from '@/components/accessibility/AudioButton';
import { ListenToPageButton } from '@/components/accessibility/ListenToPageButton';
import { cn } from '@/lib/utils';

interface AdminDashboardProps {
  onLanguageClick: () => void;
}

// Mock data
const stats = {
  totalMigrants: 1247,
  totalDoctors: 34,
  totalVisits: 3892,
  activeCases: 156,
};

const healthAlerts = [
  {
    id: '1',
    patientName: 'Suresh Yadav',
    umid: 'UMID-2024-0003',
    location: 'Kozhikode',
    issue: 'High fever for 5 days',
    severity: 'high',
    date: '2024-01-18',
  },
  {
    id: '2',
    patientName: 'Abdul Rahman',
    umid: 'UMID-2024-0045',
    location: 'Thrissur',
    issue: 'Suspected dengue symptoms',
    severity: 'high',
    date: '2024-01-17',
  },
  {
    id: '3',
    patientName: 'Ramesh Singh',
    umid: 'UMID-2024-0089',
    location: 'Kochi',
    issue: 'Chronic cough',
    severity: 'medium',
    date: '2024-01-16',
  },
];

const geofenceAlerts = [
  {
    id: '1',
    patientName: 'Suresh Yadav',
    umid: 'UMID-2024-0003',
    fromLocation: 'Kozhikode',
    toLocation: 'Malappuram',
    time: '2 hours ago',
  },
];

const recentActivity = [
  { id: '1', action: 'New patient registered', details: 'UMID-2024-0156', time: '10 mins ago' },
  { id: '2', action: 'Appointment completed', details: 'Dr. Priya Sharma', time: '25 mins ago' },
  { id: '3', action: 'Health alert raised', details: 'UMID-2024-0003', time: '1 hour ago' },
  { id: '4', action: 'New doctor registered', details: 'Dr. Meena Das', time: '2 hours ago' },
];

export function AdminDashboard({ onLanguageClick }: AdminDashboardProps) {
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState('overview');

  const pageContent = `Admin dashboard. ${stats.totalMigrants} migrant workers registered. ${stats.totalDoctors} doctors. ${stats.totalVisits} health records. ${healthAlerts.length} health alerts require attention.`;

  return (
    <div className="min-h-screen bg-background flex flex-col pb-20">
      <Header 
        showLanguageSelector 
        showLogout 
        onLanguageClick={onLanguageClick}
      />

      <main className="flex-1 p-4 max-w-4xl mx-auto w-full">
        {/* Listen to page */}
        <div className="flex justify-center mb-4">
          <ListenToPageButton pageContent={pageContent} />
        </div>

        {/* Title */}
        <div className="flex items-center gap-2 mb-6">
          <h1 className="text-2xl font-bold">{t('admin.overview')}</h1>
          <AudioButton text={t('admin.overview')} />
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <div className="card-accessible">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-xl bg-success/10 flex items-center justify-center">
                <Users size={24} className="text-success" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stats.totalMigrants.toLocaleString()}</p>
                <p className="text-sm text-muted-foreground">{t('admin.totalMigrants')}</p>
              </div>
            </div>
          </div>

          <div className="card-accessible">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center">
                <Stethoscope size={24} className="text-primary" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stats.totalDoctors}</p>
                <p className="text-sm text-muted-foreground">{t('admin.totalDoctors')}</p>
              </div>
            </div>
          </div>

          <div className="card-accessible">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-xl bg-info/10 flex items-center justify-center">
                <FileText size={24} className="text-info" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stats.totalVisits.toLocaleString()}</p>
                <p className="text-sm text-muted-foreground">{t('admin.totalVisits')}</p>
              </div>
            </div>
          </div>

          <div className="card-accessible">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-xl bg-warning/10 flex items-center justify-center">
                <Activity size={24} className="text-warning" />
              </div>
              <div>
                <p className="text-2xl font-bold">{stats.activeCases}</p>
                <p className="text-sm text-muted-foreground">Active Cases</p>
              </div>
            </div>
          </div>
        </div>

        {/* Health Alerts */}
        <div className="card-accessible mb-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <AlertTriangle size={20} className="text-destructive" />
              <h3 className="text-lg font-bold">{t('admin.flags')}</h3>
              <span className="badge-destructive">{healthAlerts.length}</span>
            </div>
            <AudioButton text={`${healthAlerts.length} health alerts requiring attention`} size="sm" />
          </div>

          <div className="space-y-3">
            {healthAlerts.map((alert) => (
              <div 
                key={alert.id} 
                className={cn(
                  'p-4 rounded-xl border-2',
                  alert.severity === 'high' 
                    ? 'border-destructive/30 bg-destructive/5' 
                    : 'border-warning/30 bg-warning/5'
                )}
              >
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-semibold">{alert.patientName}</p>
                    <p className="text-sm text-muted-foreground">{alert.umid}</p>
                    <div className="flex items-center gap-2 mt-1 text-sm">
                      <MapPin size={14} />
                      <span>{alert.location}</span>
                    </div>
                  </div>
                  <span className={cn(
                    'badge',
                    alert.severity === 'high' ? 'badge-destructive' : 'badge-warning'
                  )}>
                    {alert.severity}
                  </span>
                </div>
                <p className="mt-2 font-medium">{alert.issue}</p>
                <p className="text-sm text-muted-foreground mt-1">{alert.date}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Geofence Alerts */}
        {geofenceAlerts.length > 0 && (
          <div className="card-accessible mb-6">
            <div className="flex items-center gap-2 mb-4">
              <MapPin size={20} className="text-warning" />
              <h3 className="text-lg font-bold">{t('admin.geofence')}</h3>
              <AudioButton text="Location tracking alerts" size="sm" />
            </div>

            <div className="space-y-3">
              {geofenceAlerts.map((alert) => (
                <div key={alert.id} className="p-4 rounded-xl bg-warning/10 border border-warning/20">
                  <div className="flex items-center gap-2 mb-2">
                    <Bell size={16} className="text-warning" />
                    <span className="font-semibold">{alert.patientName}</span>
                    <span className="text-muted-foreground text-sm">({alert.umid})</span>
                  </div>
                  <p className="text-sm">
                    Moved from <strong>{alert.fromLocation}</strong> to <strong>{alert.toLocation}</strong>
                  </p>
                  <p className="text-sm text-muted-foreground mt-1">{alert.time}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Recent Activity */}
        <div className="card-accessible">
          <div className="flex items-center gap-2 mb-4">
            <TrendingUp size={20} className="text-primary" />
            <h3 className="text-lg font-bold">{t('admin.recentActivity')}</h3>
            <AudioButton text="Recent activity log" size="sm" />
          </div>

          <div className="space-y-3">
            {recentActivity.map((activity) => (
              <div key={activity.id} className="flex items-center gap-3 p-3 bg-secondary/50 rounded-lg">
                <div className="w-2 h-2 rounded-full bg-primary flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="font-medium truncate">{activity.action}</p>
                  <p className="text-sm text-muted-foreground">{activity.details}</p>
                </div>
                <span className="text-sm text-muted-foreground flex-shrink-0">
                  {activity.time}
                </span>
              </div>
            ))}
          </div>
        </div>
      </main>

      <BottomNav activeTab={activeTab} onTabChange={setActiveTab} />
    </div>
  );
}
