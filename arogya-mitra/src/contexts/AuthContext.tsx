import React, { createContext, useContext, useState } from 'react';

export type UserRole = 'migrant' | 'doctor' | 'admin' | null;

export interface User {
  id: string;
  name: string;
  role: UserRole;
  umid?: string; // For migrants
  phone?: string;
}

interface AuthContextType {
  user: User | null;
  role: UserRole;
  login: (user: User) => void;
  logout: () => void;
  setRole: (role: UserRole) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [role, setRole] = useState<UserRole>(null);

  const login = (userData: User) => {
    setUser(userData);
    setRole(userData.role);
  };

  const logout = () => {
    setUser(null);
    setRole(null);
  };

  return (
    <AuthContext.Provider value={{ user, role, login, logout, setRole }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}
