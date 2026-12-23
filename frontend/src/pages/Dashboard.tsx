import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Database, Flag, ShieldAlert, TrendingUp, UserCheck } from "lucide-react";
import { apiRequest } from "../lib/api";
import type { DashboardData, NavSection } from "../types";
import { CategoryDistributionChart, DailyTrendChart } from "../components/Charts";
import { CategoryBadge, DemoBadge, VerificationBadge } from "../components/StatusBadge";

interface DashboardProps {
  onLookupNumber: (num: string) => void;
  onNavigate: (section: NavSection) => void;
  onOpenAuth: () => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onLookupNumber, onNavigate, onOpenAuth }) => {
  const [includeDemo, setIncludeDemo] = useState(true);
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    apiRequest<DashboardData>(`/api/dashboard?include_demo=${includeDemo}`)
      .then(setData)
      .catch((err) => setError(err.message || "Unable to load dashboard analytics."))
      .finally(() => setLoading(false));
  }, [includeDemo]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Threat Intelligence Dashboard</h1>
          <p className="text-sm text-slate-400 mt-1">
            Community-powered defensive spam monitoring for Indian telecom numbers.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <label className="inline-flex items-center gap-2 text-xs text-slate-300 bg-cyber-900 border border-slate-800 px-3 py-2 rounded-lg cursor-pointer">
            <input
              type="checkbox"
              checked={includeDemo}
              onChange={(e) => setIncludeDemo(e.target.checked)}
              className="rounded border-slate-600 bg-slate-900 text-cyan-500 focus:ring-cyan-500"
            />
            <span>Include Demo Samples</span>
          </label>
          <button onClick={() => onNavigate("report")} className="cyber-btn-primary text-xs">
            <Flag className="w-3.5 h-3.5" /> Report Spam
          </button>
        </div>
      </div>

      {data && data.include_demo && data.summary.demo_sample_numbers > 0 && (
        <div className="p-3.5 rounded-xl bg-sky-500/10 border border-sky-500/30 text-xs text-sky-200 flex items-start gap-2.5">
          <AlertTriangle className="w-4 h-4 text-sky-400 shrink-0 mt-0.5" />
          <div>
            <strong>Demonstration Data Notice:</strong> {data.summary.demo_sample_numbers} synthetic demo number(s) (using
            reserved <span className="font-mono">+91 90000 00xxx</span> / <span className="font-mono">1409000xxx</span>{" "}
            test ranges) are displayed alongside{" "}
            <strong>{data.summary.live_community_numbers} live community number(s)</strong>. Toggle &ldquo;Include Demo
            Samples&rdquo; off at any time to view live community submissions exclusively.
          </div>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-sm text-rose-200">{error}</div>
      )}

      {loading && !data ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="cyber-card p-5 h-28 animate-pulse bg-slate-900/60" />
          ))}
        </div>
      ) : (
        data && (
          <>
            {/* KPI Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="cyber-card p-5">
                <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
                  <span>Total Numbers Reported</span>
                  <Database className="w-4 h-4 text-cyan-400" />
                </div>
                <div className="text-3xl font-bold font-mono text-white">{data.summary.total_numbers_reported}</div>
                <div className="text-[11px] text-slate-400 mt-1">
                  {data.summary.live_community_numbers} live &middot; {data.summary.demo_sample_numbers} demo
                </div>
              </div>

              <div className="cyber-card p-5">
                <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
                  <span>Verified Spam Patterns</span>
                  <ShieldAlert className="w-4 h-4 text-rose-400" />
                </div>
                <div className="text-3xl font-bold font-mono text-rose-300">{data.summary.total_verified_spam}</div>
                <div className="text-[11px] text-slate-400 mt-1">
                  {data.summary.community_corroborated} corroborated &middot; {data.summary.under_dispute} disputed
                </div>
              </div>

              <div className="cyber-card p-5">
                <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
                  <span>Total Incident Reports</span>
                  <TrendingUp className="w-4 h-4 text-amber-400" />
                </div>
                <div className="text-3xl font-bold font-mono text-white">{data.summary.total_reports}</div>
                <div className="text-[11px] text-slate-400 mt-1">
                  {data.summary.live_community_reports} live &middot; {data.summary.demo_sample_reports} demo
                </div>
              </div>

              <div className="cyber-card p-5">
                <div className="flex items-center justify-between text-slate-400 text-xs mb-2">
                  <span>Personal Statistics</span>
                  <UserCheck className="w-4 h-4 text-emerald-400" />
                </div>
                {data.personal_stats ? (
                  <>
                    <div className="text-3xl font-bold font-mono text-emerald-300">
                      {data.personal_stats.reports_submitted}
                    </div>
                    <div className="text-[11px] text-slate-400 mt-1">
                      Community reports &middot; {data.personal_stats.private_call_records} private logs
                    </div>
                  </>
                ) : (
                  <div className="space-y-2 mt-1">
                    <p className="text-xs text-slate-400">Sign in to track personal stats & private call history.</p>
                    <button onClick={onOpenAuth} className="text-xs text-cyan-400 hover:text-cyan-300 font-semibold">
                      Sign In &rarr;
                    </button>
                  </div>
                )}
              </div>
            </div>

            {/* Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="cyber-card p-5">
                <h2 className="text-sm font-semibold text-white mb-4">Suspicious Number Trends</h2>
                <DailyTrendChart data={data.daily_trends} />
              </div>

              <div className="cyber-card p-5">
                <h2 className="text-sm font-semibold text-white mb-4">Reported Call Categories</h2>
                <CategoryDistributionChart data={data.category_distribution} />
              </div>
            </div>

            {/* Most Frequently Reported + Recent Reports */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="cyber-card p-5">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-sm font-semibold text-white">Most Frequently Reported Numbers</h2>
                  <button
                    onClick={() => onNavigate("community")}
                    className="text-xs text-cyan-400 hover:text-cyan-300"
                  >
                    View all &rarr;
                  </button>
                </div>

                {data.top_reported_numbers.length === 0 ? (
                  <p className="text-sm text-slate-400 py-6 text-center">No reported numbers yet.</p>
                ) : (
                  <div className="divide-y divide-slate-800/80">
                    {data.top_reported_numbers.map((item) => (
                      <div
                        key={item.normalized_number}
                        className="py-3 flex items-center justify-between gap-3 hover:bg-slate-800/30 px-2 rounded-lg transition cursor-pointer"
                        onClick={() => onLookupNumber(item.normalized_number)}
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="font-mono text-sm font-semibold text-cyan-300">{item.display_number}</span>
                            {item.is_demo && <DemoBadge />}
                          </div>
                          <div className="flex items-center gap-2 mt-1 flex-wrap">
                            <CategoryBadge category={item.primary_category} />
                            <VerificationBadge status={item.verification_status} />
                          </div>
                        </div>
                        <div className="text-right shrink-0">
                          <div className="text-sm font-mono font-bold text-white">{item.confidence_score}/100</div>
                          <div className="text-[11px] text-slate-400">{item.total_reports} reports</div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="cyber-card p-5">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-sm font-semibold text-white">Recent Community Reports</h2>
                  <CheckCircle2 className="w-4 h-4 text-slate-500" />
                </div>

                {data.recent_reports.length === 0 ? (
                  <p className="text-sm text-slate-400 py-6 text-center">No recent reports in current filter.</p>
                ) : (
                  <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
                    {data.recent_reports.map((rep) => (
                      <div
                        key={rep.id}
                        className="p-3 rounded-lg bg-cyber-950/70 border border-slate-800/80 hover:border-slate-700 transition cursor-pointer"
                        onClick={() => onLookupNumber(rep.normalized_number)}
                      >
                        <div className="flex items-center justify-between gap-2 mb-1">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-xs font-semibold text-cyan-300">{rep.display_number}</span>
                            {rep.is_demo && <DemoBadge />}
                          </div>
                          <span className="text-[11px] text-slate-500">
                            {new Date(rep.call_timestamp).toLocaleDateString("en-IN", {
                              day: "2-digit",
                              month: "short",
                            })}
                          </span>
                        </div>
                        <p className="text-xs text-slate-300 line-clamp-2 mb-2">{rep.description}</p>
                        <CategoryBadge category={rep.category} />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )
      )}
    </div>
  );
};
