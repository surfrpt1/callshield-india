import React, { useState } from "react";
import { Download, Shield, Smartphone, Trash2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiDownloadBlob } from "../lib/api";

interface SettingsProps {
  onOpenAuth: () => void;
  canInstallPwa: boolean;
  onInstallPwa: () => void;
}

export const Settings: React.FC<SettingsProps> = ({ onOpenAuth, canInstallPwa, onInstallPwa }) => {
  const { user, logout, deleteAccount } = useAuth();
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");

  const handleExportAll = async () => {
    setStatusMsg("");
    try {
      await apiDownloadBlob("/api/auth/export", {}, "callshield_personal_data_export.json");
      setStatusMsg("Your personal data export (JSON) has been downloaded.");
    } catch {
      setStatusMsg("Unable to export personal data. Please check your connection.");
    }
  };

  const handleDelete = async () => {
    await deleteAccount();
    setConfirmDelete(false);
    setStatusMsg("Account and all private personal call records permanently deleted.");
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Settings & Privacy Controls</h1>
        <p className="text-sm text-slate-400 mt-1">
          Manage your account, export or delete personal data, and install CallShield India as a PWA.
        </p>
      </div>

      {statusMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-xs text-emerald-200">
          {statusMsg}
        </div>
      )}

      {/* Account & Data Portability */}
      <div className="cyber-card p-6 space-y-4">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <Shield className="w-4 h-4 text-cyan-400" /> Account & Personal Data Rights
        </h2>

        {user ? (
          <div className="space-y-4">
            <div className="p-3.5 rounded-lg bg-cyber-950 border border-slate-800 text-xs space-y-1">
              <div>
                <span className="text-slate-400">Username:</span>{" "}
                <span className="font-mono text-white font-semibold">{user.username}</span>
              </div>
              <div>
                <span className="text-slate-400">Email:</span>{" "}
                <span className="text-slate-200">{user.email || "Not provided (minimal data mode)"}</span>
              </div>
              <div>
                <span className="text-slate-400">Joined:</span>{" "}
                <span className="text-slate-300">{new Date(user.created_at).toLocaleDateString("en-IN")}</span>
              </div>
            </div>

            <div className="flex flex-wrap gap-3">
              <button onClick={handleExportAll} className="cyber-btn-secondary text-xs">
                <Download className="w-3.5 h-3.5 text-cyan-400" /> Export My Data (JSON)
              </button>
              <button onClick={logout} className="cyber-btn-secondary text-xs">
                Sign Out
              </button>
              {!confirmDelete ? (
                <button
                  onClick={() => setConfirmDelete(true)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-300 text-xs font-medium px-3.5 py-2"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Delete Account
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <button
                    onClick={handleDelete}
                    className="rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold px-3.5 py-2"
                  >
                    Confirm Permanent Deletion
                  </button>
                  <button onClick={() => setConfirmDelete(false)} className="text-xs text-slate-400 hover:text-white">
                    Cancel
                  </button>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            <p className="text-xs text-slate-400">
              You are browsing anonymously. Public number lookups, pattern analysis, and complaint drafting work without
              an account. Sign in only if you want encrypted private Call History storage.
            </p>
            <button onClick={onOpenAuth} className="cyber-btn-primary text-xs">
              Sign In / Create Account
            </button>
          </div>
        )}
      </div>

      {/* PWA Installation Guide */}
      <div className="cyber-card p-6 space-y-4">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Smartphone className="w-4 h-4 text-cyan-400" /> Install CallShield India (PWA)
          </h2>
          {canInstallPwa && (
            <button onClick={onInstallPwa} className="cyber-btn-primary text-xs py-1.5">
              Install Now
            </button>
          )}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-slate-300">
          <div className="p-3.5 rounded-lg bg-cyber-950 border border-slate-800 space-y-1">
            <div className="font-semibold text-cyan-300">Android (Chrome / Edge / Brave)</div>
            <p className="text-slate-400">
              Tap the browser menu (&vellip;) and choose <strong>Add to Home screen</strong> or <strong>Install app</strong>.
            </p>
          </div>
          <div className="p-3.5 rounded-lg bg-cyber-950 border border-slate-800 space-y-1">
            <div className="font-semibold text-cyan-300">iPhone & iPad (Safari)</div>
            <p className="text-slate-400">
              Tap the <strong>Share</strong> button, scroll down, and tap <strong>Add to Home Screen</strong>. Supports
              full-screen standalone mode with safe-area padding.
            </p>
          </div>
          <div className="p-3.5 rounded-lg bg-cyber-950 border border-slate-800 space-y-1 sm:col-span-2">
            <div className="font-semibold text-cyan-300">Windows / macOS / Linux (Desktop Chrome or Edge)</div>
            <p className="text-slate-400">
              Click the install icon in the address bar (or use the &ldquo;Install App&rdquo; button in the sidebar) to
              run CallShield India as a standalone desktop window.
            </p>
          </div>
        </div>
      </div>

      {/* Native OS Restrictions & Future Integration Points */}
      <div className="cyber-card p-6 space-y-3">
        <h2 className="text-sm font-semibold text-white">OS Call-Blocking Boundaries & Native Integration Hooks</h2>
        <p className="text-xs text-slate-300 leading-relaxed">
          As a Progressive Web Application (PWA), CallShield India respects browser and mobile OS security sandboxes: it{" "}
          <strong>cannot directly intercept, read, or block incoming cellular calls</strong> on Android or iOS.
        </p>
        <p className="text-xs text-slate-400 leading-relaxed">
          The backend REST API (<span className="font-mono text-cyan-300">/api/numbers/lookup</span> and{" "}
          <span className="font-mono text-cyan-300">/api/numbers/community</span>) is designed with clean JSON schemas
          to serve future open-source native companion modules using Android&apos;s{" "}
          <span className="font-mono">CallScreeningService</span> API and Apple&apos;s iOS{" "}
          <span className="font-mono">CXCallDirectoryExtensionContext</span>.
        </p>
      </div>
    </div>
  );
};
