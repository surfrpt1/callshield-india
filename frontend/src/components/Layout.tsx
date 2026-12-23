import React, { useState } from "react";
import {
  Activity,
  Database,
  Download,
  FileText,
  Flag,
  History,
  Info,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  Search,
  Settings as SettingsIcon,
  ShieldCheck,
  WifiOff,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import type { NavSection } from "../types";

interface LayoutProps {
  activeSection: NavSection;
  onNavigate: (section: NavSection) => void;
  onOpenAuth: () => void;
  isOffline: boolean;
  canInstallPwa: boolean;
  onInstallPwa: () => void;
  children: React.ReactNode;
}

const NAV_ITEMS: Array<{ id: NavSection; label: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "intelligence", label: "Number Intelligence", icon: Search },
  { id: "report", label: "Report Spam", icon: Flag },
  { id: "history", label: "Call History", icon: History },
  { id: "patterns", label: "Pattern Analysis", icon: Activity },
  { id: "community", label: "Community Database", icon: Database },
  { id: "complaints", label: "Complaint Generator", icon: FileText },
  { id: "settings", label: "Settings", icon: SettingsIcon },
  { id: "about", label: "About Project", icon: Info },
];

export const Layout: React.FC<LayoutProps> = ({
  activeSection,
  onNavigate,
  onOpenAuth,
  isOffline,
  canInstallPwa,
  onInstallPwa,
  children,
}) => {
  const { user, logout } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleSelect = (id: NavSection) => {
    onNavigate(id);
    setMobileMenuOpen(false);
  };

  return (
    <div className="min-h-dvh flex flex-col lg:flex-row bg-cyber-950 text-slate-100 safe-x">
      {/* Desktop / iPad Landscape Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 bg-cyber-900 border-r border-slate-800/90 safe-top safe-bottom">
        <div className="flex items-center gap-3 px-5 py-5 border-b border-slate-800/90">
          <div className="w-9 h-9 rounded-xl bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center text-cyan-400">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-white">CallShield India</div>
            <div className="text-[11px] text-cyan-400/90 font-mono">DEFENSIVE INTEL PWA</div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeSection === item.id;
            return (
              <button
                key={item.id}
                onClick={() => handleSelect(item.id)}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  active
                    ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/30"
                    : "text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/90 space-y-2.5">
          {canInstallPwa && (
            <button onClick={onInstallPwa} className="cyber-btn-secondary w-full text-xs py-2">
              <Download className="w-3.5 h-3.5 text-cyan-400" />
              Install App
            </button>
          )}
          {user ? (
            <div className="flex items-center justify-between gap-2 px-3 py-2 rounded-lg bg-cyber-950 border border-slate-800">
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white truncate">{user.username}</div>
                <div className="text-[10px] text-emerald-400">Private vault active</div>
              </div>
              <button
                onClick={logout}
                className="p-1.5 text-slate-400 hover:text-rose-300 rounded"
                title="Sign out"
                aria-label="Sign out"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <button onClick={onOpenAuth} className="cyber-btn-primary w-full text-xs py-2">
              <LogIn className="w-3.5 h-3.5" />
              Sign In / Register
            </button>
          )}
        </div>
      </aside>

      {/* Mobile / Tablet Top Header */}
      <header className="lg:hidden sticky top-0 z-30 bg-cyber-900/95 backdrop-blur border-b border-slate-800 safe-top">
        <div className="flex items-center justify-between px-4 h-14">
          <button
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="p-2 -ml-2 rounded-lg text-slate-300 hover:bg-slate-800"
            aria-label="Toggle navigation menu"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>

          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-cyan-400" />
            <span className="font-bold text-sm text-white">CallShield India</span>
          </div>

          {user ? (
            <button
              onClick={() => handleSelect("settings")}
              className="text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 font-medium"
            >
              {user.username}
            </button>
          ) : (
            <button
              onClick={onOpenAuth}
              className="text-xs px-2.5 py-1.5 rounded-lg bg-cyan-500 text-slate-950 font-semibold"
            >
              Sign In
            </button>
          )}
        </div>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <nav className="px-3 pb-4 pt-2 border-t border-slate-800 bg-cyber-900 grid grid-cols-1 sm:grid-cols-2 gap-1.5">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = activeSection === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => handleSelect(item.id)}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium ${
                    active
                      ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/30"
                      : "text-slate-300 hover:bg-slate-800"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{item.label}</span>
                </button>
              );
            })}
            {canInstallPwa && (
              <button onClick={onInstallPwa} className="cyber-btn-secondary sm:col-span-2 text-xs py-2 mt-1">
                <Download className="w-4 h-4 text-cyan-400" /> Install CallShield India PWA
              </button>
            )}
          </nav>
        )}
      </header>

      {/* Main Content Area */}
      <main className="flex-1 lg:pl-64 min-w-0 safe-bottom">
        {isOffline && (
          <div className="bg-amber-500/15 border-b border-amber-500/40 px-4 py-2 text-xs text-amber-200 flex items-center justify-center gap-2">
            <WifiOff className="w-4 h-4 shrink-0" />
            <span>Offline mode active — cached intelligence and local Indian number normalization remain available.</span>
          </div>
        )}
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-6">{children}</div>
      </main>
    </div>
  );
};
