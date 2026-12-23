import React, { useState } from "react";
import { CheckCircle2, Flag, ShieldAlert, Upload } from "lucide-react";
import { apiRequest, ApiError } from "../lib/api";
import { normalizeIndianNumberClient } from "../lib/normalize";
import { CATEGORY_LABELS, type CallCategory, type SpamReportItem } from "../types";

interface ReportSpamProps {
  onLookupNumber: (num: string) => void;
}

export const ReportSpam: React.FC<ReportSpamProps> = ({ onLookupNumber }) => {
  const nowLocal = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);

  const [phoneNumber, setPhoneNumber] = useState("");
  const [callTimestamp, setCallTimestamp] = useState(nowLocal);
  const [category, setCategory] = useState<CallCategory>("telemarketing");
  const [callerIdLabel, setCallerIdLabel] = useState("");
  const [description, setDescription] = useState("");
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState<SpamReportItem | null>(null);

  const preview = phoneNumber.trim() ? normalizeIndianNumberClient(phoneNumber) : null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setCreated(null);
    setSubmitting(true);

    try {
      const form = new FormData();
      form.append("phone_number", phoneNumber);
      form.append("call_timestamp", new Date(callTimestamp).toISOString());
      form.append("category", category);
      form.append("description", description);
      if (callerIdLabel.trim()) form.append("caller_id_label", callerIdLabel.trim());
      if (evidenceFile) form.append("evidence", evidenceFile);

      const res = await apiRequest<SpamReportItem>("/api/reports", {
        method: "POST",
        body: form,
      });
      setCreated(res);
      setPhoneNumber("");
      setCallerIdLabel("");
      setDescription("");
      setEvidenceFile(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit report.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Report Suspected Spam Call</h1>
        <p className="text-sm text-slate-400 mt-1">
          Share defensive spam intelligence with the community. Single reports remain clearly labeled as unverified
          allegations until independently corroborated.
        </p>
      </div>

      <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 flex items-start gap-2.5">
        <ShieldAlert className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <div>
          <strong>Privacy & Anti-Doxxing Policy:</strong> Describe only the call behavior (e.g., silent call, loan pitch,
          OTP request). Never submit personal details (Aadhaar, PAN, email addresses, home addresses) of alleged callers.
        </div>
      </div>

      {created && (
        <div className="p-4 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-sm text-emerald-200 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div className="flex items-start gap-2.5">
            <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold">Report recorded for {created.display_number}</div>
              <div className="text-xs text-emerald-300/80">
                Confidence score and prefix-cluster patterns have been recalculated.
              </div>
            </div>
          </div>
          <button
            onClick={() => onLookupNumber(created.normalized_number)}
            className="cyber-btn-secondary text-xs py-1.5 shrink-0"
          >
            View Intelligence &rarr;
          </button>
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-sm text-rose-200">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="cyber-card p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Phone Number *</label>
            <input
              type="text"
              required
              value={phoneNumber}
              onChange={(e) => setPhoneNumber(e.target.value)}
              placeholder="+91 98765 43210 or 140xxxxxxx"
              className="cyber-input font-mono"
            />
            {preview && (
              <p className={`text-[11px] mt-1 ${preview.valid ? "text-emerald-400" : "text-amber-300"}`}>
                {preview.valid ? `Normalized: ${preview.displayNumber} (${preview.numberType})` : preview.error}
              </p>
            )}
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Date & Time of Call *</label>
            <input
              type="datetime-local"
              required
              value={callTimestamp}
              onChange={(e) => setCallTimestamp(e.target.value)}
              className="cyber-input"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Call Category *</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as CallCategory)}
              className="cyber-input"
            >
              {Object.entries(CATEGORY_LABELS).map(([k, label]) => (
                <option key={k} value={k}>
                  {label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Caller-ID Display Name <span className="text-slate-500">(optional, unverified)</span>
            </label>
            <input
              type="text"
              maxLength={80}
              value={callerIdLabel}
              onChange={(e) => setCallerIdLabel(e.target.value)}
              placeholder="e.g. Personal Loan Offer"
              className="cyber-input"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Call Description * <span className="text-slate-500">(min 10 chars, no personal PII)</span>
          </label>
          <textarea
            required
            minLength={10}
            maxLength={1500}
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe what happened during the call (e.g., silent call dropped after 3 seconds, unsolicited loan pitch, fake KYC threat)..."
            className="cyber-input"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-300 mb-1.5">
            Optional Evidence Attachment <span className="text-slate-500">(PNG, JPEG, WEBP, PDF, TXT &le; 5 MB)</span>
          </label>
          <label className="flex items-center gap-3 px-4 py-3 rounded-lg border border-dashed border-slate-700 bg-cyber-950/60 hover:border-cyan-500/60 cursor-pointer transition">
            <Upload className="w-4 h-4 text-cyan-400 shrink-0" />
            <span className="text-xs text-slate-300 truncate">
              {evidenceFile ? `${evidenceFile.name} (${Math.round(evidenceFile.size / 1024)} KB)` : "Choose screenshot or call evidence file..."}
            </span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.webp,.pdf,.txt"
              onChange={(e) => setEvidenceFile(e.target.files?.[0] || null)}
              className="hidden"
            />
          </label>
        </div>

        <div className="flex items-center justify-between pt-2">
          <span className="text-[11px] text-slate-500">Duplicate reports within 24h are automatically filtered.</span>
          <button type="submit" disabled={submitting} className="cyber-btn-primary">
            <Flag className="w-4 h-4" />
            {submitting ? "Submitting..." : "Submit Community Report"}
          </button>
        </div>
      </form>
    </div>
  );
};
