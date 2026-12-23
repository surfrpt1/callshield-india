import React, { useEffect, useState } from "react";
import { AlertCircle, FileWarning, Scale, Search, ShieldAlert } from "lucide-react";
import { apiRequest, ApiError } from "../lib/api";
import { normalizeIndianNumberClient } from "../lib/normalize";
import type { NumberIntelligence as NumberIntelType } from "../types";
import { CategoryBadge, DemoBadge, VerificationBadge } from "../components/StatusBadge";

interface NumberIntelligenceProps {
  initialQuery?: string;
  onStartComplaint: (number: string) => void;
}

export const NumberIntelligence: React.FC<NumberIntelligenceProps> = ({
  initialQuery = "",
  onStartComplaint,
}) => {
  const [query, setQuery] = useState(initialQuery);
  const [intel, setIntel] = useState<NumberIntelType | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Dispute form state
  const [showDispute, setShowDispute] = useState(false);
  const [disputeReason, setDisputeReason] = useState("misclassified");
  const [disputeText, setDisputeText] = useState("");
  const [disputeMsg, setDisputeMsg] = useState("");
  const [disputeSubmitting, setDisputeSubmitting] = useState(false);

  const clientPreview = query.trim() ? normalizeIndianNumberClient(query) : null;

  const runLookup = async (raw: string) => {
    const trimmed = raw.trim();
    if (!trimmed) return;
    setLoading(true);
    setError("");
    setDisputeMsg("");
    setShowDispute(false);
    try {
      const res = await apiRequest<NumberIntelType>(`/api/numbers/lookup?q=${encodeURIComponent(trimmed)}`);
      setIntel(res);
    } catch (err) {
      setIntel(null);
      setError(err instanceof ApiError ? err.message : "Lookup failed. Check connection or number format.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialQuery) {
      setQuery(initialQuery);
      runLookup(initialQuery);
    }
  }, [initialQuery]);

  const handleDisputeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!intel) return;
    setDisputeSubmitting(true);
    setDisputeMsg("");
    try {
      await apiRequest(`/api/numbers/${encodeURIComponent(intel.normalized.normalized_number)}/disputes`, {
        method: "POST",
        body: JSON.stringify({ reason: disputeReason, explanation: disputeText }),
      });
      setDisputeText("");
      setShowDispute(false);
      setDisputeMsg("Dispute logged. Confidence score has been adjusted and flagged as Under Dispute.");
      await runLookup(intel.normalized.normalized_number);
    } catch (err) {
      setDisputeMsg(err instanceof ApiError ? err.message : "Could not submit dispute.");
    } finally {
      setDisputeSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Number Intelligence</h1>
        <p className="text-sm text-slate-400 mt-1">
          Normalize Indian phone numbers and inspect explainable community spam signals.
        </p>
      </div>

      {/* Search Card */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          runLookup(query);
        }}
        className="cyber-card p-5 space-y-3"
      >
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter Indian number: e.g. +91 90000 00101, 1409000123, 011-23456789"
              className="cyber-input pl-10 font-mono"
              aria-label="Indian phone number"
            />
          </div>
          <button type="submit" disabled={loading || !query.trim()} className="cyber-btn-primary">
            {loading ? "Analyzing..." : "Analyze Number"}
          </button>
        </div>

        {clientPreview && (
          <div className="text-xs flex flex-wrap items-center gap-2 text-slate-400">
            {clientPreview.valid ? (
              <>
                <span className="text-emerald-400">Normalized:</span>
                <span className="font-mono text-slate-200">{clientPreview.displayNumber}</span>
                <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-mono text-[11px]">
                  {clientPreview.numberType}
                </span>
              </>
            ) : (
              <span className="text-amber-300">{clientPreview.error}</span>
            )}
          </div>
        )}
      </form>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-sm text-rose-200">{error}</div>
      )}

      {disputeMsg && (
        <div className="p-4 rounded-xl bg-violet-500/15 border border-violet-500/40 text-sm text-violet-200">
          {disputeMsg}
        </div>
      )}

      {intel && (
        <div className="space-y-6">
          {/* Header Intelligence Summary */}
          <div className="cyber-card p-6">
            <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
              <div className="space-y-2">
                <div className="flex items-center gap-2.5 flex-wrap">
                  <span className="text-2xl font-mono font-bold text-cyan-300">
                    {intel.normalized.display_number}
                  </span>
                  {intel.is_demo && <DemoBadge />}
                  <VerificationBadge status={intel.verification_status} />
                </div>
                <p className="text-xs text-slate-400">{intel.normalized.regulatory_note}</p>
                <div className="flex flex-wrap gap-2 pt-1">
                  <span className="text-xs bg-slate-800 px-2.5 py-1 rounded-md text-slate-300 font-mono">
                    Prefix Block: {intel.normalized.prefix_block}
                  </span>
                  <span className="text-xs bg-slate-800 px-2.5 py-1 rounded-md text-slate-300">
                    {intel.total_reports} report(s) from {intel.unique_reporters} unique reporter(s)
                  </span>
                  {intel.found && <CategoryBadge category={intel.primary_category} />}
                </div>
              </div>

              <div className="flex flex-col items-start md:items-end gap-2">
                <div className="text-right">
                  <div className="text-xs text-slate-400">Explainable Confidence Score</div>
                  <div className="text-4xl font-mono font-bold text-white">
                    {intel.confidence_score}
                    <span className="text-base text-slate-500">/100</span>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => onStartComplaint(intel.normalized.normalized_number)}
                    className="cyber-btn-secondary text-xs py-1.5"
                  >
                    <FileWarning className="w-3.5 h-3.5 text-amber-400" /> Draft UCC Complaint
                  </button>
                  {intel.found && (
                    <button
                      onClick={() => setShowDispute((v) => !v)}
                      className="cyber-btn-secondary text-xs py-1.5"
                    >
                      <Scale className="w-3.5 h-3.5 text-violet-400" /> Dispute / Correct
                    </button>
                  )}
                </div>
              </div>
            </div>

            {/* Caller-ID Anti-Spoofing Disclaimer */}
            <div className="mt-4 p-3 rounded-lg bg-slate-900/90 border border-slate-800 text-xs text-slate-300 flex items-start gap-2">
              <AlertCircle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              <div>
                <strong>Attribution Safeguard:</strong> {intel.caller_id_disclaimer}
                {intel.caller_id_labels_observed.length > 0 && (
                  <div className="mt-1 text-slate-400">
                    Unverified labels observed:{" "}
                    <span className="text-slate-200">{intel.caller_id_labels_observed.join(", ")}</span>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Dispute Form */}
          {showDispute && (
            <form onSubmit={handleDisputeSubmit} className="cyber-card p-5 border-violet-500/40 space-y-4">
              <h3 className="text-sm font-semibold text-violet-200">Submit Classification Dispute / Correction</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Dispute Reason</label>
                  <select
                    value={disputeReason}
                    onChange={(e) => setDisputeReason(e.target.value)}
                    className="cyber-input"
                  >
                    <option value="misclassified">Misclassified category</option>
                    <option value="reassigned_number">Number reassigned by telecom carrier</option>
                    <option value="legitimate_service">Legitimate consented service number</option>
                    <option value="inaccurate_details">Inaccurate report details</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Explanation (no personal PII)</label>
                  <input
                    type="text"
                    required
                    minLength={15}
                    value={disputeText}
                    onChange={(e) => setDisputeText(e.target.value)}
                    placeholder="Explain why the current classification should be reviewed..."
                    className="cyber-input"
                  />
                </div>
              </div>
              <button type="submit" disabled={disputeSubmitting} className="cyber-btn-primary text-xs">
                {disputeSubmitting ? "Submitting..." : "Submit Dispute"}
              </button>
            </form>
          )}

          {/* Explainable Score Factors + Recurring Patterns */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="cyber-card p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white">Explainable Scoring Breakdown</h2>
              {intel.score_factors.length === 0 ? (
                <p className="text-sm text-slate-400">No active scoring factors for this number.</p>
              ) : (
                <div className="space-y-3">
                  {intel.score_factors.map((f) => (
                    <div key={f.rule_id} className="p-3 rounded-lg bg-cyber-950/70 border border-slate-800">
                      <div className="flex items-center justify-between text-xs mb-1">
                        <span className="font-semibold text-slate-200">{f.label}</span>
                        <span className={`font-mono font-bold ${f.points < 0 ? "text-violet-300" : "text-cyan-300"}`}>
                          {f.points >= 0 ? `+${f.points}` : f.points}
                          {f.max_points > 0 ? ` / ${f.max_points}` : ""}
                        </span>
                      </div>
                      <p className="text-xs text-slate-400">{f.explanation}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="cyber-card p-5 space-y-4">
              <div>
                <h2 className="text-sm font-semibold text-white mb-2">Detected Patterns</h2>
                <ul className="space-y-2 text-xs text-slate-300">
                  {intel.recurring_patterns.map((p, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <ShieldAlert className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
                      <span>{p}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {intel.open_disputes.length > 0 && (
                <div className="pt-3 border-t border-slate-800">
                  <h3 className="text-xs font-semibold text-violet-300 uppercase tracking-wider mb-2">
                    Open Disputes ({intel.open_disputes.length})
                  </h3>
                  <div className="space-y-2">
                    {intel.open_disputes.map((d) => (
                      <div key={d.id} className="p-2.5 rounded-lg bg-violet-500/10 border border-violet-500/30 text-xs">
                        <div className="font-medium text-violet-200">{d.reason.replace("_", " ")}</div>
                        <div className="text-slate-300 mt-0.5">{d.explanation}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Community Reports List */}
          <div className="cyber-card p-5">
            <h2 className="text-sm font-semibold text-white mb-4">
              Community Reports ({intel.recent_reports.length})
            </h2>
            {intel.recent_reports.length === 0 ? (
              <p className="text-sm text-slate-400">
                No community reports have been submitted for {intel.normalized.display_number}.
              </p>
            ) : (
              <div className="space-y-3">
                {intel.recent_reports.map((r) => (
                  <div key={r.id} className="p-4 rounded-lg bg-cyber-950/70 border border-slate-800">
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <div className="flex items-center gap-2">
                        <CategoryBadge category={r.category} />
                        {r.is_demo && <DemoBadge />}
                        {r.has_evidence && (
                          <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                            Evidence Attached
                          </span>
                        )}
                      </div>
                      <span className="text-xs font-mono text-slate-400">
                        Call time: {new Date(r.call_timestamp).toLocaleString("en-IN")}
                      </span>
                    </div>
                    <p className="text-sm text-slate-200">{r.description}</p>
                    {r.caller_id_label && (
                      <p className="text-xs text-slate-400 mt-1.5">
                        Displayed Caller-ID (unverified): <span className="text-slate-300">{r.caller_id_label}</span>
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
