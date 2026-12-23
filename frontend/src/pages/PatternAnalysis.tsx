import React, { useEffect, useState } from "react";
import { Activity, Layers, Radio, Zap } from "lucide-react";
import { apiRequest } from "../lib/api";
import type { PatternAnalysisData } from "../types";
import { CategoryBadge, DemoBadge, VerificationBadge } from "../components/StatusBadge";

interface PatternAnalysisProps {
  onLookupNumber: (num: string) => void;
}

export const PatternAnalysis: React.FC<PatternAnalysisProps> = ({ onLookupNumber }) => {
  const [includeDemo, setIncludeDemo] = useState(true);
  const [data, setData] = useState<PatternAnalysisData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiRequest<PatternAnalysisData>(`/api/patterns?include_demo=${includeDemo}`)
      .then(setData)
      .finally(() => setLoading(false));
  }, [includeDemo]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Pattern Analysis Engine</h1>
          <p className="text-sm text-slate-400 mt-1">
            Rule-based, explainable detection of prefix-block clusters, silent auto-dialers, and reporting bursts.
          </p>
        </div>

        <label className="inline-flex items-center gap-2 text-xs text-slate-300 bg-cyber-900 border border-slate-800 px-3 py-2 rounded-lg cursor-pointer self-start">
          <input
            type="checkbox"
            checked={includeDemo}
            onChange={(e) => setIncludeDemo(e.target.checked)}
            className="rounded border-slate-600 bg-slate-900 text-cyan-500"
          />
          <span>Include Demo Samples</span>
        </label>
      </div>

      {loading || !data ? (
        <div className="cyber-card p-8 text-center text-sm text-slate-400">Running rule-based pattern scan...</div>
      ) : (
        <>
          <div className="p-3.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-xs text-cyan-200">
            <strong>Explainability Guarantee:</strong> {data.methodology_note}
          </div>

          {/* Suspicious Prefix Clusters */}
          <div className="cyber-card p-5 space-y-4">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-cyan-400" />
              Suspicious Number Prefix Clusters ({data.suspicious_clusters.length})
            </h2>

            {data.suspicious_clusters.length === 0 ? (
              <p className="text-sm text-slate-400">No multi-number prefix clusters detected in current dataset.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {data.suspicious_clusters.map((cluster) => (
                  <div key={cluster.prefix_block} className="p-4 rounded-xl bg-cyber-950/80 border border-slate-800 space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-base font-bold text-cyan-300">{cluster.prefix_block}xxxxx</span>
                        {cluster.is_demo && <DemoBadge />}
                      </div>
                      <span className="text-xs font-mono text-amber-300">
                        Avg Score {cluster.average_confidence}/100
                      </span>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-slate-400">
                      <span>{cluster.number_count} numbers</span>
                      <span>&middot;</span>
                      <span>{cluster.total_reports} total reports</span>
                      <CategoryBadge category={cluster.dominant_category} />
                    </div>
                    <div className="space-y-1.5 pt-2 border-t border-slate-800/80">
                      {cluster.numbers.map((n) => (
                        <button
                          key={n.normalized_number}
                          onClick={() => onLookupNumber(n.normalized_number)}
                          className="w-full flex items-center justify-between text-xs px-2.5 py-1.5 rounded bg-slate-900/80 hover:bg-slate-800 transition"
                        >
                          <span className="font-mono text-slate-200">{n.display_number}</span>
                          <span className="text-slate-400">
                            {n.total_reports} reports &middot; <strong className="text-cyan-300">{n.confidence_score}</strong>
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Silent Call Patterns + Velocity Alerts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="cyber-card p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Radio className="w-4 h-4 text-cyan-400" />
                Automated / Silent Call Signatures ({data.silent_call_patterns.length})
              </h2>
              {data.silent_call_patterns.length === 0 ? (
                <p className="text-sm text-slate-400">No recurring silent-call numbers detected.</p>
              ) : (
                <div className="space-y-2.5">
                  {data.silent_call_patterns.map((item) => (
                    <div
                      key={item.normalized_number}
                      onClick={() => onLookupNumber(item.normalized_number)}
                      className="p-3 rounded-lg bg-cyber-950/70 border border-slate-800 hover:border-cyan-500/40 cursor-pointer flex items-center justify-between gap-3"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-semibold text-cyan-300">{item.display_number}</span>
                          {item.is_demo && <DemoBadge />}
                        </div>
                        <div className="mt-1">
                          <VerificationBadge status={item.verification_status} />
                        </div>
                      </div>
                      <div className="text-right font-mono text-xs">
                        <div className="text-white font-bold">{item.confidence_score}/100</div>
                        <div className="text-slate-400">{item.total_reports} reports</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="cyber-card p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Zap className="w-4 h-4 text-amber-400" />
                48-Hour Reporting Velocity Alerts ({data.velocity_alerts.length})
              </h2>
              {data.velocity_alerts.length === 0 ? (
                <p className="text-sm text-slate-400">No high-velocity bursts in the last 48 hours.</p>
              ) : (
                <div className="space-y-2.5">
                  {data.velocity_alerts.map((v) => (
                    <div
                      key={v.normalized_number}
                      onClick={() => onLookupNumber(v.normalized_number)}
                      className="p-3 rounded-lg bg-cyber-950/70 border border-slate-800 hover:border-amber-500/40 cursor-pointer flex items-center justify-between gap-3"
                    >
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-semibold text-amber-300">{v.display_number}</span>
                          {v.is_demo && <DemoBadge />}
                        </div>
                        <div className="mt-1">
                          <CategoryBadge category={v.primary_category} />
                        </div>
                      </div>
                      <div className="text-right font-mono text-xs">
                        <div className="text-amber-300 font-bold">{v.reports_last_48h} in 48h</div>
                        <div className="text-slate-400">Score {v.confidence_score}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Transparent Scoring Model Specification */}
          <div className="cyber-card p-5 space-y-3">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Activity className="w-4 h-4 text-emerald-400" />
              Explainable Confidence Scoring Rules (Max 100 Points)
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {data.scoring_model.map((rule) => (
                <div key={rule.rule_id} className="p-3.5 rounded-lg bg-cyber-950/70 border border-slate-800">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-semibold text-white">{rule.label}</span>
                    <span className="text-xs font-mono text-cyan-400">+{rule.max_points} pts</span>
                  </div>
                  <p className="text-xs text-slate-400 leading-relaxed">{rule.description}</p>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
