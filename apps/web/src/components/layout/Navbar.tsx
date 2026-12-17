import React, { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  Bell,
  Bot,
  Briefcase,
  ChevronLeft,
  ChevronRight,
  FileText,
  Kanban,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  Radar,
  User as UserIcon,
  X,
} from 'lucide-react';
import { api } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { AuthModal } from '../auth/AuthModal';
import { BrandLogo } from '../common/BrandLogo';
import { NotificationDrawer } from './NotificationDrawer';

interface NavItem {
  to: string;
  label: string;
  shortLabel: string;
  icon: React.ComponentType<{ className?: string }>;
  section: 'discovery' | 'workspace';
}

export const NAV_ITEMS: NavItem[] = [
  { to: '/', label: 'Dashboard', shortLabel: 'Home', icon: LayoutDashboard, section: 'discovery' },
  { to: '/radar', label: 'Job Radar', shortLabel: 'Radar', icon: Radar, section: 'discovery' },
  { to: '/matches', label: 'Match Feed', shortLabel: 'Matches', icon: Briefcase, section: 'discovery' },
  { to: '/applications', label: 'Kanban Tracker', shortLabel: 'Tracker', icon: Kanban, section: 'workspace' },
  { to: '/ai-studio', label: 'AI Agent Studio', shortLabel: 'AI Studio', icon: Bot, section: 'workspace' },
  { to: '/resumes', label: 'Resume Studio', shortLabel: 'Resumes', icon: FileText, section: 'workspace' },
  { to: '/profile', label: 'Profile & Targets', shortLabel: 'Profile', icon: UserIcon, section: 'workspace' },
];

const MOBILE_BOTTOM_ITEMS = NAV_ITEMS.slice(0, 5);

interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ collapsed, onToggleCollapse }) => {
  const { user, logout, openAuthModal } = useAuth();

  const discoveryItems = NAV_ITEMS.filter((i) => i.section === 'discovery');
  const workspaceItems = NAV_ITEMS.filter((i) => i.section === 'workspace');

  const renderGroup = (title: string, items: NavItem[]) => (
    <div className="space-y-1">
      {!collapsed && (
        <div className="px-3 pb-1 text-[11px] font-bold uppercase tracking-wider text-slate-500">
          {title}
        </div>
      )}
      {items.map((item) => {
        const Icon = item.icon;
        return (
          <NavLink
            key={item.to}
            to={item.to}
            title={collapsed ? item.label : undefined}
            className={({ isActive }) =>
              `flex items-center ${collapsed ? 'justify-center px-2' : 'px-3'} py-2.5 rounded-xl text-sm font-medium transition-all duration-150 ${
                isActive
                  ? 'bg-brand-600/15 text-brand-300 border border-brand-500/30 shadow-sm'
                  : 'text-slate-300 hover:text-white hover:bg-slate-800/75 border border-transparent'
              }`
            }
          >
            <Icon className="w-[18px] h-[18px] shrink-0" />
            {!collapsed && <span className="ml-3 truncate">{item.label}</span>}
          </NavLink>
        );
      })}
    </div>
  );

  return (
    <aside
      className={`hidden lg:flex flex-col fixed inset-y-0 left-0 bg-[#14161a] border-r border-slate-800/90 transition-[width] duration-200 z-40 ${
        collapsed ? 'w-[76px]' : 'w-64'
      }`}
    >
      {/* Brand Header */}
      <div className={`h-16 flex items-center border-b border-slate-800/90 px-4 ${collapsed ? 'justify-center' : 'justify-between'}`}>
        <NavLink to="/" className="flex items-center gap-3 min-w-0">
          <BrandLogo className="w-9 h-9 shrink-0 shadow-sm" />
          {!collapsed && (
            <div className="min-w-0">
              <div className="text-base font-bold tracking-tight text-slate-50 truncate">
                Job<span className="text-brand-400">Finder</span>
              </div>
              <div className="text-[10px] font-medium text-slate-400 uppercase tracking-wider truncate">
                Career Workspace
              </div>
            </div>
          )}
        </NavLink>

        {!collapsed && (
          <button
            onClick={onToggleCollapse}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            title="Collapse sidebar"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
        )}
      </div>

      {collapsed && (
        <div className="flex justify-center pt-3">
          <button
            onClick={onToggleCollapse}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
            title="Expand sidebar"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Navigation Links */}
      <nav className="flex-1 overflow-y-auto px-3 py-5 space-y-6">
        {renderGroup('Discovery', discoveryItems)}
        {renderGroup('Workspace', workspaceItems)}
      </nav>

      {/* Bottom User Card */}
      <div className="p-3 border-t border-slate-800/90 bg-[#121418]">
        {user ? (
          <div className={`flex items-center ${collapsed ? 'justify-center flex-col gap-2' : 'justify-between gap-2'}`}>
            <NavLink
              to="/profile"
              className="flex items-center gap-2.5 min-w-0 p-1.5 rounded-xl hover:bg-slate-800/70 transition flex-1"
            >
              <div className="w-8 h-8 rounded-full bg-brand-600 flex items-center justify-center text-xs font-bold text-white shrink-0">
                {user.full_name ? user.full_name[0].toUpperCase() : user.email[0].toUpperCase()}
              </div>
              {!collapsed && (
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-slate-50 truncate">
                    {user.full_name || user.email.split('@')[0]}
                  </p>
                  <p className="text-[11px] text-slate-400 truncate">
                    {user.profile?.location || user.email}
                  </p>
                </div>
              )}
            </NavLink>
            <button
              onClick={logout}
              className="p-2 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition shrink-0"
              title="Sign Out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={openAuthModal}
            className={`w-full py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-xs font-semibold transition flex items-center justify-center gap-2`}
          >
            <LogIn className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Sign In</span>}
          </button>
        )}
      </div>
    </aside>
  );
};

export const Navbar: React.FC = () => {
  const { user, logout, isAuthModalOpen, openAuthModal, closeAuthModal } = useAuth();
  const location = useLocation();
  const [unreadCount, setUnreadCount] = useState(0);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  const currentNav = NAV_ITEMS.find((i) => i.to === location.pathname) || NAV_ITEMS[0];

  const fetchUnread = async () => {
    if (!user) return;
    try {
      const res = await api.getUnreadCount();
      setUnreadCount(res.unread_count || 0);
    } catch {
      // Ignore
    }
  };

  useEffect(() => {
    if (user) {
      fetchUnread();
      const interval = setInterval(fetchUnread, 30000);
      return () => clearInterval(interval);
    } else {
      setUnreadCount(0);
    }
  }, [user]);

  useEffect(() => {
    setIsMobileMenuOpen(false);
  }, [location.pathname]);

  return (
    <>
      {/* Top Bar */}
      <header className="sticky top-0 z-30 w-full bg-[#14161a]/95 backdrop-blur-md border-b border-slate-800/90">
        <div className="w-full px-4 sm:px-6 lg:px-8 h-14 sm:h-16 flex items-center justify-between gap-3">
          {/* Left: Mobile Menu + Brand (on <lg) or Page Context (on lg+) */}
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setIsMobileMenuOpen(true)}
              className="lg:hidden p-2 -ml-1 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800 transition"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            <NavLink to="/" className="flex lg:hidden items-center gap-2.5 min-w-0">
              <BrandLogo className="w-8 h-8 shrink-0" />
              <span className="text-base font-bold tracking-tight text-slate-50 truncate">
                Job<span className="text-brand-400">Finder</span>
              </span>
            </NavLink>

            <div className="hidden lg:flex items-center gap-2.5 min-w-0">
              <currentNav.icon className="w-5 h-5 text-brand-400 shrink-0" />
              <h2 className="text-sm font-semibold text-slate-50 tracking-tight truncate">
                {currentNav.label}
              </h2>
              <span className="text-slate-600">•</span>
              <span className="text-xs text-slate-400 truncate">
                Global Career Discovery & Application Pipeline
              </span>
            </div>
          </div>

          {/* Right Actions */}
          <div className="flex items-center gap-2 sm:gap-3 shrink-0">
            {user ? (
              <>
                <button
                  onClick={() => setIsDrawerOpen(true)}
                  className="relative p-2 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800 transition"
                  aria-label="Notifications"
                >
                  <Bell className="w-5 h-5" />
                  {unreadCount > 0 && (
                    <span className="absolute top-1.5 right-1.5 w-4 h-4 rounded-full bg-brand-500 text-[10px] font-bold text-white flex items-center justify-center ring-2 ring-[#14161a]">
                      {unreadCount}
                    </span>
                  )}
                </button>

                <NavLink
                  to="/profile"
                  className="flex items-center gap-2 pl-1.5 pr-2.5 sm:pr-3 py-1 rounded-full bg-slate-800/90 border border-slate-700 hover:border-brand-500/50 transition"
                >
                  <div className="w-7 h-7 rounded-full bg-brand-600 flex items-center justify-center text-xs font-bold text-white">
                    {user.full_name ? user.full_name[0].toUpperCase() : user.email[0].toUpperCase()}
                  </div>
                  <span className="text-xs font-semibold text-slate-200 hidden sm:inline max-w-[140px] truncate">
                    {user.full_name || user.email.split('@')[0]}
                  </span>
                </NavLink>

                <button
                  onClick={logout}
                  className="hidden sm:inline-flex lg:hidden p-2 rounded-xl text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition"
                  title="Sign Out"
                >
                  <LogOut className="w-4 h-4" />
                </button>
              </>
            ) : (
              <button
                onClick={openAuthModal}
                className="px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-xs font-semibold transition flex items-center gap-1.5 shadow-sm"
              >
                <LogIn className="w-4 h-4" />
                <span>Sign In</span>
              </button>
            )}
          </div>
        </div>
      </header>

      {/* Mobile & Tablet Slide-Over Drawer */}
      {isMobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-black/75 backdrop-blur-sm"
            onClick={() => setIsMobileMenuOpen(false)}
          />
          <div className="relative w-72 max-w-[85vw] bg-[#14161a] border-r border-slate-800 h-full flex flex-col z-10 animate-in slide-in-from-left duration-200">
            <div className="h-14 px-4 flex items-center justify-between border-b border-slate-800">
              <div className="flex items-center gap-2.5">
                <BrandLogo className="w-8 h-8" />
                <span className="text-base font-bold text-slate-50">
                  Job<span className="text-brand-400">Finder</span>
                </span>
              </div>
              <button
                onClick={() => setIsMobileMenuOpen(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <nav className="flex-1 overflow-y-auto p-3 space-y-1">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3.5 py-3 rounded-xl text-sm font-medium transition ${
                        isActive
                          ? 'bg-brand-600/15 text-brand-300 border border-brand-500/30'
                          : 'text-slate-300 hover:text-white hover:bg-slate-800'
                      }`
                    }
                  >
                    <Icon className="w-5 h-5 shrink-0" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>

            <div className="p-4 border-t border-slate-800">
              {user ? (
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-white truncate">{user.full_name || user.email}</p>
                    <p className="text-xs text-slate-400 truncate">{user.email}</p>
                  </div>
                  <button
                    onClick={logout}
                    className="px-3 py-2 rounded-xl bg-slate-800 text-rose-400 hover:bg-slate-700 text-xs font-bold flex items-center gap-1.5"
                  >
                    <LogOut className="w-4 h-4" />
                    Sign Out
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => {
                    setIsMobileMenuOpen(false);
                    openAuthModal();
                  }}
                  className="w-full py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 text-white text-sm font-semibold flex items-center justify-center gap-2"
                >
                  <LogIn className="w-4 h-4" />
                  Sign In / Register
                </button>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Mobile Bottom Tab Bar */}
      <nav className="fixed bottom-0 inset-x-0 z-30 lg:hidden bg-[#14161a]/95 backdrop-blur-md border-t border-slate-800 px-1 py-1.5 flex items-center justify-around">
        {MOBILE_BOTTOM_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex flex-col items-center justify-center py-1 px-2 rounded-xl text-[11px] font-semibold transition min-w-[58px] ${
                  isActive ? 'text-brand-400' : 'text-slate-400 hover:text-slate-200'
                }`
              }
            >
              <Icon className="w-5 h-5 mb-0.5" />
              <span className="truncate">{item.shortLabel}</span>
            </NavLink>
          );
        })}
      </nav>

      <NotificationDrawer
        isOpen={isDrawerOpen}
        onClose={() => setIsDrawerOpen(false)}
        onUpdateCount={fetchUnread}
      />

      <AuthModal
        isOpen={isAuthModalOpen}
        onClose={closeAuthModal}
      />
    </>
  );
};
