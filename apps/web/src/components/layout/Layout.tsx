import React, { useState } from 'react';
import { LogIn } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { BrandLogo } from '../common/BrandLogo';
import { Navbar, Sidebar } from './Navbar';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isLoading, openAuthModal } = useAuth();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  return (
    <div className="min-h-screen w-full bg-[#101114] text-slate-100 selection:bg-brand-600/35 selection:text-white">
      {/* Fixed Desktop Sidebar locked to viewport */}
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
      />

      {/* Full-Scale Main Area offset cleanly by fixed sidebar width on lg+ */}
      <div
        className={`flex flex-col min-h-screen w-full min-w-0 pb-20 lg:pb-0 transition-[padding] duration-200 ${
          sidebarCollapsed ? 'lg:pl-[76px]' : 'lg:pl-64'
        }`}
      >
        {/* Guest Notice Banner */}
        {!user && !isLoading && (
          <div className="bg-brand-950/90 border-b border-brand-500/25 px-4 sm:px-6 lg:px-8 py-2.5 text-xs sm:text-sm text-brand-100 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 flex-1 min-w-0">
              <BrandLogo className="w-5 h-5 shrink-0" />
              <span className="leading-snug">
                Welcome to <strong>Job Finder</strong> — sign in or create an account to browse verified live jobs, view compatibility scores, and track applications.
              </span>
            </div>
            <button
              onClick={openAuthModal}
              className="px-3.5 py-1.5 bg-brand-600 hover:bg-brand-500 text-white text-xs font-semibold rounded-lg transition flex items-center gap-1.5 shrink-0 shadow-sm"
            >
              <LogIn className="w-3.5 h-3.5" />
              Sign In Now
            </button>
          </div>
        )}

        <Navbar />

        <main className="flex-1 w-full min-w-0 px-4 sm:px-6 lg:px-8 xl:px-10 py-6 sm:py-8">
          {children}
        </main>

        <footer className="border-t border-slate-800/80 py-5 px-4 sm:px-6 lg:px-8 text-center sm:text-left flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-400">
          <p>© 2026 Job Finder • Multi-Portal Career Discovery & Application Workspace</p>
          <p className="text-slate-500">Live Feeds: Internshala, Naukri, Instahyre, Greenhouse, Lever & RemoteOK</p>
        </footer>
      </div>
    </div>
  );
};
