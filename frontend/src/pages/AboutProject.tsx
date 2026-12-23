import React from "react";
import { BookOpen, CheckCircle2, Lock, Scale, ShieldCheck } from "lucide-react";

export const AboutProject: React.FC = () => {
  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">About CallShield India</h1>
        <p className="text-sm text-slate-400 mt-1">
          An open-source, privacy-first, strictly defensive anti-spam calling intelligence platform for India.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="cyber-card p-5 space-y-2.5">
          <div className="flex items-center gap-2 text-cyan-400 font-semibold text-sm">
            <ShieldCheck className="w-4 h-4" /> Defensive & Lawful Principles
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">
            CallShield India exists solely to help citizens identify suspicious call patterns, maintain personal
            evidence records, and file lawful UCC complaints through official TRAI and telecom operator channels.
          </p>
          <ul className="text-xs text-slate-400 space-y-1 pt-1 list-disc pl-4">
            <li>Zero retaliation, call flooding, harassment, or automated dialing.</li>
            <li>Zero unauthorized telecom infrastructure access or surveillance.</li>
            <li>No publishing of personal identifying information (PII) of alleged callers.</li>
          </ul>
        </div>

        <div className="cyber-card p-5 space-y-2.5">
          <div className="flex items-center gap-2 text-emerald-400 font-semibold text-sm">
            <Lock className="w-4 h-4" /> Privacy-First Architecture
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">
            Private personal call records are strictly isolated per authenticated account and never leak into public
            community searches. Reporter duplicate detection uses salted SHA-256 hashes rather than storing raw IP
            addresses.
          </p>
          <ul className="text-xs text-slate-400 space-y-1 pt-1 list-disc pl-4">
            <li>Minimal account fields (optional email, bcrypt password hashing).</li>
            <li>One-click full JSON personal data export and permanent account deletion.</li>
            <li>100% free and open-source dependencies (MIT License).</li>
          </ul>
        </div>
      </div>

      <div className="cyber-card p-5 space-y-3">
        <div className="flex items-center gap-2 text-amber-300 font-semibold text-sm">
          <Scale className="w-4 h-4" /> Fairness, Verification & Dispute Safeguards
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs text-slate-300">
          <div className="p-3 rounded-lg bg-cyber-950 border border-slate-800">
            <div className="font-semibold text-white mb-1">Allegation vs. Verified</div>
            <p className="text-slate-400">
              Single or low-volume reports are always marked as <em>Unverified Allegations</em>. High-confidence
              verification requires independent multi-reporter corroboration.
            </p>
          </div>
          <div className="p-3 rounded-lg bg-cyber-950 border border-slate-800">
            <div className="font-semibold text-white mb-1">No Caller-ID Attribution</div>
            <p className="text-slate-400">
              Caller-ID strings can be spoofed. CallShield India never claims a number belongs to an organization merely
              because of its displayed label.
            </p>
          </div>
          <div className="p-3 rounded-lg bg-cyber-950 border border-slate-800">
            <div className="font-semibold text-white mb-1">Active Dispute Flow</div>
            <p className="text-slate-400">
              Any number can be disputed (e.g., carrier reassignment or misclassification), immediately reducing its
              confidence score and flagging it for review.
            </p>
          </div>
        </div>
      </div>

      <div className="cyber-card p-5 space-y-2.5">
        <div className="flex items-center gap-2 text-cyan-300 font-semibold text-sm">
          <BookOpen className="w-4 h-4" /> Open-Source Stack & Licensing
        </div>
        <div className="flex flex-wrap gap-2 text-xs font-mono text-slate-300">
          {[
            "React + TypeScript",
            "Vite + Tailwind CSS",
            "Python + FastAPI",
            "SQLAlchemy (SQLite / PostgreSQL)",
            "ReportLab PDF",
            "PWA + Service Worker",
            "MIT License",
          ].map((tag) => (
            <span key={tag} className="px-2.5 py-1 rounded-md bg-slate-800/80 border border-slate-700 inline-flex items-center gap-1.5">
              <CheckCircle2 className="w-3 h-3 text-emerald-400" /> {tag}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
};
