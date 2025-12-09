import React, { useState } from 'react';
import { useAuth, UserRole } from '@/contexts/AuthContext';
import { LanguageSelector } from '@/components/landing/LanguageSelector';
import { RoleSelector } from '@/components/landing/RoleSelector';
import { DoctorLogin } from '@/components/auth/DoctorLogin';
import { MigrantLogin } from '@/components/auth/MigrantLogin';
import { AdminLogin } from '@/components/auth/AdminLogin';
import { DoctorDashboard } from '@/components/doctor/DoctorDashboard';
import { MigrantDashboard } from '@/components/migrant/MigrantDashboard';
import { AdminDashboard } from '@/components/admin/AdminDashboard';

type AppScreen = 'language' | 'role' | 'login' | 'dashboard';

const Index = () => {
  const { user, role, logout } = useAuth();
  const [screen, setScreen] = useState<AppScreen>('language');
  const [selectedRole, setSelectedRole] = useState<UserRole>(null);

  const handleLanguageComplete = () => {
    setScreen('role');
  };

  const handleRoleSelect = (role: UserRole) => {
    setSelectedRole(role);
    setScreen('login');
  };

  const handleLogin = () => {
    setScreen('dashboard');
  };

  const handleBack = () => {
    if (screen === 'login') {
      setScreen('role');
      setSelectedRole(null);
    } else if (screen === 'role') {
      setScreen('language');
    }
  };

  const handleLanguageClick = () => {
    setScreen('language');
  };

  // If logged in, show dashboard
  if (user && screen === 'dashboard') {
    switch (role) {
      case 'doctor':
        return <DoctorDashboard onLanguageClick={handleLanguageClick} />;
      case 'migrant':
        return <MigrantDashboard onLanguageClick={handleLanguageClick} />;
      case 'admin':
        return <AdminDashboard onLanguageClick={handleLanguageClick} />;
    }
  }

  // Show appropriate screen
  switch (screen) {
    case 'language':
      return <LanguageSelector onComplete={handleLanguageComplete} />;
    
    case 'role':
      return (
        <RoleSelector 
          onRoleSelect={handleRoleSelect} 
          onLanguageClick={handleLanguageClick}
        />
      );
    
    case 'login':
      switch (selectedRole) {
        case 'doctor':
          return (
            <DoctorLogin 
              onBack={handleBack} 
              onLogin={handleLogin}
              onLanguageClick={handleLanguageClick}
            />
          );
        case 'migrant':
          return (
            <MigrantLogin 
              onBack={handleBack} 
              onLogin={handleLogin}
              onLanguageClick={handleLanguageClick}
            />
          );
        case 'admin':
          return (
            <AdminLogin 
              onBack={handleBack} 
              onLogin={handleLogin}
              onLanguageClick={handleLanguageClick}
            />
          );
        default:
          return (
            <RoleSelector 
              onRoleSelect={handleRoleSelect}
              onLanguageClick={handleLanguageClick}
            />
          );
      }
    
    default:
      return <LanguageSelector onComplete={handleLanguageComplete} />;
  }
};

export default Index;
