import React from "react";
import { CATEGORY_LABELS, type CallCategory } from "../types";

export const VerificationBadge: React.FC<{ status: string }> = ({ status }) => {
  const styles: Record<string, { bg: string; label: string }> = {
    verified_spam: {
      bg: "bg-rose-500/15 text-rose-300 border-rose-500/40",
      label: "Verified Spam Pattern",
    },
    community_corroborated: {
      bg: "bg-amber-500/15 text-amber-300 border-amber-500/40",
      label: "Community Corroborated",
    },
    unverified_allegation: {
      bg: "bg-slate-700/60 text-slate-300 border-slate-600/60",
      label: "Unverified Allegation",
    },
    under_dispute: {
      bg: "bg-violet-500/15 text-violet-300 border-violet-500/40",
      label: "Under Dispute",
    },
    cleared: {
      bg: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
      label: "Cleared",
    },
  };
  const cfg = styles[status] || styles.unverified_allegation;
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${cfg.bg}`}>
      {cfg.label}
    </span>
  );
};

export const CategoryBadge: React.FC<{ category: string }> = ({ category }) => {
  const label = CATEGORY_LABELS[category as CallCategory] || category;
  const colorMap: Record<string, string> = {
    financial_fraud: "bg-rose-500/15 text-rose-300 border-rose-500/30",
    suspected_scam: "bg-orange-500/15 text-orange-300 border-orange-500/30",
    automated_silent: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
    telemarketing: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    harassment: "bg-fuchsia-500/15 text-fuchsia-300 border-fuchsia-500/30",
    unknown: "bg-slate-700/50 text-slate-300 border-slate-600/50",
  };
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border ${
        colorMap[category] || colorMap.unknown
      }`}
    >
      {label}
    </span>
  );
};

export const DemoBadge: React.FC = () => (
  <span
    title="Synthetic demonstration record — clearly separated from live community submissions"
    className="inline-flex items-center px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wider bg-sky-500/15 text-sky-300 border border-sky-500/40"
  >
    Demo Sample
  </span>
);
