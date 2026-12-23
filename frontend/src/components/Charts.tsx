import React from "react";
import { CATEGORY_LABELS, type CallCategory } from "../types";

interface TrendPoint {
  date: string;
  label: string;
  community_reports: number;
  demo_reports: number;
  total: number;
}

export const DailyTrendChart: React.FC<{ data: TrendPoint[] }> = ({ data }) => {
  const maxVal = Math.max(4, ...data.map((d) => d.total));

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between text-xs text-slate-400">
        <span>7-Day Reporting Activity</span>
        <div className="flex items-center gap-4">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-cyan-400" /> Community
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-sky-700/80" /> Demo Samples
          </span>
        </div>
      </div>

      <div className="grid grid-cols-7 gap-2 items-end h-40 pt-4 px-1" role="img" aria-label="7-day spam report trend chart">
        {data.map((d) => {
          const commPct = (d.community_reports / maxVal) * 100;
          const demoPct = (d.demo_reports / maxVal) * 100;
          return (
            <div key={d.date} className="flex flex-col items-center h-full justify-end gap-1.5">
              <span className="text-[11px] font-mono text-slate-400">{d.total}</span>
              <div className="w-full max-w-[34px] h-28 bg-slate-800/50 rounded-t-md flex flex-col justify-end overflow-hidden border border-slate-800">
                {d.community_reports > 0 && (
                  <div
                    style={{ height: `${commPct}%` }}
                    className="w-full bg-cyan-400 transition-all duration-300"
                    title={`${d.label}: ${d.community_reports} community report(s)`}
                  />
                )}
                {d.demo_reports > 0 && (
                  <div
                    style={{ height: `${demoPct}%` }}
                    className="w-full bg-sky-700/80 transition-all duration-300"
                    title={`${d.label}: ${d.demo_reports} demo sample(s)`}
                  />
                )}
              </div>
              <span className="text-[11px] text-slate-400 truncate">{d.label}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const CategoryDistributionChart: React.FC<{
  data: Array<{ category: string; count: number }>;
}> = ({ data }) => {
  const total = data.reduce((acc, item) => acc + item.count, 0) || 1;
  const barColors: Record<string, string> = {
    financial_fraud: "bg-rose-500",
    suspected_scam: "bg-orange-400",
    automated_silent: "bg-cyan-400",
    telemarketing: "bg-amber-400",
    harassment: "bg-fuchsia-400",
    unknown: "bg-slate-400",
  };

  if (data.length === 0) {
    return <p className="text-sm text-slate-400 py-8 text-center">No categorized reports in current filter.</p>;
  }

  return (
    <div className="space-y-3">
      {data.map((item) => {
        const pct = Math.round((item.count / total) * 100);
        const label = CATEGORY_LABELS[item.category as CallCategory] || item.category;
        return (
          <div key={item.category} className="space-y-1">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-200 font-medium">{label}</span>
              <span className="font-mono text-slate-400">
                {item.count} ({pct}%)
              </span>
            </div>
            <div className="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
              <div
                style={{ width: `${pct}%` }}
                className={`h-full rounded-full transition-all duration-300 ${barColors[item.category] || "bg-cyan-500"}`}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
};
