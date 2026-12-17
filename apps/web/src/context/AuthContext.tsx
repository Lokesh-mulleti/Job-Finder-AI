import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../api/client';
import { User } from '../types';

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  isAuthModalOpen: boolean;
  openAuthModal: () => void;
  closeAuthModal: () => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const cachedUser = api.getCachedUser();
  const cachedToken = api.getToken();

  const [user, setUser] = useState<User | null>(cachedUser);
  const [isLoading, setIsLoading] = useState(!cachedUser && !cachedToken);
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(!cachedUser && !cachedToken);

  const openAuthModal = () => setIsAuthModalOpen(true);
  const closeAuthModal = () => setIsAuthModalOpen(false);

  const refreshUser = async () => {
    try {
      const u = await api.getCurrentUser();
      setUser(u);
    } catch {
      api.clearToken();
      setUser(null);
    }
  };

  const login = async (email: string, password: string) => {
    setIsLoading(true);
    try {
      const res = await api.login(email, password);
      try {
        const u = await api.getCurrentUser();
        setUser(u);
      } catch {
        setUser(res.user);
      }
      setIsAuthModalOpen(false);
    } finally {
      setIsLoading(false);
    }
  };

  const register = async (email: string, password: string, fullName: string) => {
    setIsLoading(true);
    try {
      const res = await api.register(email, password, fullName);
      try {
        const u = await api.getCurrentUser();
        setUser(u);
      } catch {
        setUser(res.user);
      }
      setIsAuthModalOpen(false);
    } finally {
      setIsLoading(false);
    }
  };

  const logout = () => {
    api.clearToken();
    setUser(null);
    setIsAuthModalOpen(true);
  };

  useEffect(() => {
    const init = async () => {
      const existingToken = api.getToken();
      if (existingToken) {
        try {
          const u = await api.getCurrentUser();
          setUser(u);
          setIsLoading(false);
          setIsAuthModalOpen(false);
          return;
        } catch {
          // Token expired or invalid signature: clear stale state
          api.clearToken();
        }
      }

      // No authenticated user: prompt with login dialogue
      setUser(null);
      setIsLoading(false);
      setIsAuthModalOpen(true);
    };

    init();
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoading,
        isAuthModalOpen,
        openAuthModal,
        closeAuthModal,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
