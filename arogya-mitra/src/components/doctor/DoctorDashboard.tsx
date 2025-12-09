import React, { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Header } from '@/components/layout/Header';
import { BottomNav } from '@/components/layout/BottomNav';
import { PatientList, Patient } from './PatientList';
import { AddPatientForm } from './AddPatientForm';
import { PatientDetail } from './PatientDetail';

type View = 'list' | 'add' | 'detail';

interface DoctorDashboardProps {
  onLanguageClick: () => void;
}

export function DoctorDashboard({ onLanguageClick }: DoctorDashboardProps) {
  const { logout } = useAuth();
  const [activeTab, setActiveTab] = useState('patients');
  const [view, setView] = useState<View>('list');
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);

  const handleSelectPatient = (patient: Patient) => {
    setSelectedPatient(patient);
    setView('detail');
  };

  const handleBack = () => {
    setView('list');
    setSelectedPatient(null);
  };

  const renderContent = () => {
    switch (view) {
      case 'add':
        return (
          <AddPatientForm
            onBack={handleBack}
            onSave={() => setView('list')}
          />
        );
      case 'detail':
        return selectedPatient ? (
          <PatientDetail
            patient={selectedPatient}
            onBack={handleBack}
          />
        ) : null;
      default:
        return (
          <PatientList
            onAddPatient={() => setView('add')}
            onSelectPatient={handleSelectPatient}
          />
        );
    }
  };

  return (
    <div className="min-h-screen bg-background flex flex-col pb-20">
      <Header 
        showLanguageSelector 
        showLogout 
        onLanguageClick={onLanguageClick}
      />

      <main className="flex-1 p-4 max-w-2xl mx-auto w-full">
        {renderContent()}
      </main>

      <BottomNav activeTab={activeTab} onTabChange={setActiveTab} />
    </div>
  );
}
