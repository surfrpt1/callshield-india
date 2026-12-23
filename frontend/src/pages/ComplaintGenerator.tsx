import React, { useEffect, useState } from "react";
import { AlertTriangle, Check, Copy, Download, FileText, Plus, Trash2 } from "lucide-react";
import { apiDownloadBlob, apiRequest, ApiError } from "../lib/api";
import { CATEGORY_LABELS, type CallCategory, type ComplaintResponse } from "../types";

interface IncidentDraft {
  phone_number: string;
  call_timestamp: string;
  category: CallCategory;
  description: string;
  caller_id_label: string;
  evidence_note: string;
}

interface ComplaintGeneratorProps {
  initialNumber?: string;
}

export const ComplaintGenerator: React.FC<ComplaintGeneratorProps> = ({ initialNumber = "" }) => {
  const nowLocal = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);

  const [operator, setOperator] = useState<"jio" | "trai" | "airtel" | "vi" | "bsnl" | "other">("jio");
  const [complainantName, setComplainantName] = useState("");
  const [complainantNumber, setComplainantNumber] = useState("");
  const [complainantCircle, setComplainantCircle] = useState("Rajasthan");
  const [dndRegistered, setDndRegistered] = useState(true);
  const [incidents, setIncidents] = useState<IncidentDraft[]>([
    {
      phone_number: initialNumber,
      call_timestamp: nowLocal,
      category: "telemarketing",
      description: "",
      caller_id_label: "",
      evidence_note: "",
    },
  ]);

  const [result, setResult] = useState<ComplaintResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (initialNumber) {
      setIncidents((prev) => {
        const copy = [...prev];
        copy[0] = { ...copy[0], phone_number: initialNumber };
        return copy;
      });
    }
  }, [initialNumber]);

  const buildPayload = () => ({
    operator,
    complainant_name: complainantName,
    complainant_number: complainantNumber,
    complainant_circle: complainantCircle,
    dnd_registered: dndRegistered,
    incidents: incidents.map((inc) => ({
      phone_number: inc.phone_number,
      call_timestamp: new Date(inc.call_timestamp).toISOString(),
      category: inc.category,
      description: inc.description,
      caller_id_label: inc.caller_id_label || null,
      evidence_note: inc.evidence_note || null,
    })),
  });

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await apiRequest<ComplaintResponse>("/api/complaints/generate", {
        method: "POST",
        body: JSON.stringify(buildPayload()),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate complaint package.");
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async (format: "csv" | "pdf") => {
    try {
      await apiDownloadBlob(
        `/api/complaints/export-${format}`,
        { method: "POST", body: JSON.stringify(buildPayload()) },
        `callshield_ucc_${operator}_${format === "pdf" ? "complaint.pdf" : "evidence.csv"}`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : `Failed to download ${format.toUpperCase()}.`);
    }
  };

  const copyEmail = async () => {
    if (!result) return;
    await navigator.clipboard.writeText(`Subject: ${result.email_subject}\n\n${result.email_body}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const updateIncident = (idx: number, field: keyof IncidentDraft, val: string) => {
    setIncidents((prev) => prev.map((item, i) => (i === idx ? { ...item, [field]: val } : item)));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">TRAI & Telecom UCC Complaint Generator</h1>
        <p className="text-sm text-slate-400 mt-1">
          Build structured, reviewable UCC complaint packages for Jio, TRAI, Airtel, Vi, BSNL, and other Indian
          operators. Exports formal email drafts, evidence checklists, CSVs, and PDF reports.
        </p>
      </div>

      <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 flex items-start gap-2.5">
        <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
        <div>
          <strong>Manual Review & User Authorization Only:</strong> CallShield India generates downloadable drafts for
          you to review and file via official channels (TRAI DND App, SMS/Call 1909, or your operator&apos;s portal). It
          never submits complaints automatically. Under TRAI&apos;s updated TCCCPR rules (2025/2026), complaints filed
          within <strong>7 days</strong> are actionable; older incidents are logged as informational reports.
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-500/40 text-sm text-rose-200">{error}</div>
      )}

      <form onSubmit={handleGenerate} className="cyber-card p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Operator Template *</label>
            <select
              value={operator}
              onChange={(e) => setOperator(e.target.value as typeof operator)}
              className="cyber-input"
            >
              <option value="jio">Reliance Jio (Jio UCC)</option>
              <option value="trai">TRAI TCCCPR General Template</option>
              <option value="airtel">Bharti Airtel</option>
              <option value="vi">Vodafone Idea (Vi)</option>
              <option value="bsnl">BSNL</option>
              <option value="other">Other Indian Telecom Operator</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Your Name *</label>
            <input
              type="text"
              required
              minLength={2}
              value={complainantName}
              onChange={(e) => setComplainantName(e.target.value)}
              placeholder="Subscriber Full Name"
              className="cyber-input"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Your Affected Mobile Number *</label>
            <input
              type="text"
              required
              value={complainantNumber}
              onChange={(e) => setComplainantNumber(e.target.value)}
              placeholder="+91 98xxxxxxxx"
              className="cyber-input font-mono"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Telecom Circle / State</label>
            <input
              type="text"
              value={complainantCircle}
              onChange={(e) => setComplainantCircle(e.target.value)}
              placeholder="e.g. Rajasthan, Delhi, Maharashtra"
              className="cyber-input"
            />
          </div>
        </div>

        <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
          <input
            type="checkbox"
            checked={dndRegistered}
            onChange={(e) => setDndRegistered(e.target.checked)}
            className="rounded border-slate-600 bg-slate-900 text-cyan-500"
          />
          <span>
            My number is registered on NCPR / DND (note: not required to complain about unregistered 10-digit mobile
            spammers)
          </span>
        </label>

        {/* Incidents */}
        <div className="space-y-4 pt-2 border-t border-slate-800">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Reported Call Incidents ({incidents.length})</h2>
            <button
              type="button"
              onClick={() =>
                setIncidents((prev) => [
                  ...prev,
                  {
                    phone_number: "",
                    call_timestamp: nowLocal,
                    category: "telemarketing",
                    description: "",
                    caller_id_label: "",
                    evidence_note: "",
                  },
                ])
              }
              className="cyber-btn-secondary text-xs py-1.5"
            >
              <Plus className="w-3.5 h-3.5" /> Add Incident
            </button>
          </div>

          {incidents.map((inc, idx) => (
            <div key={idx} className="p-4 rounded-xl bg-cyber-950/70 border border-slate-800 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-mono text-cyan-400">Incident #{idx + 1}</span>
                {incidents.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setIncidents((prev) => prev.filter((_, i) => i !== idx))}
                    className="text-xs text-rose-400 hover:text-rose-300 inline-flex items-center gap-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Remove
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  required
                  value={inc.phone_number}
                  onChange={(e) => updateIncident(idx, "phone_number", e.target.value)}
                  placeholder="Spammer number (+91...)"
                  className="cyber-input font-mono"
                />
                <input
                  type="datetime-local"
                  required
                  value={inc.call_timestamp}
                  onChange={(e) => updateIncident(idx, "call_timestamp", e.target.value)}
                  className="cyber-input"
                />
                <select
                  value={inc.category}
                  onChange={(e) => updateIncident(idx, "category", e.target.value)}
                  className="cyber-input"
                >
                  {Object.entries(CATEGORY_LABELS).map(([k, label]) => (
                    <option key={k} value={k}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input
                  type="text"
                  value={inc.caller_id_label}
                  onChange={(e) => updateIncident(idx, "caller_id_label", e.target.value)}
                  placeholder="Displayed Caller-ID (optional)"
                  className="cyber-input"
                />
                <input
                  type="text"
                  value={inc.evidence_note}
                  onChange={(e) => updateIncident(idx, "evidence_note", e.target.value)}
                  placeholder="Evidence reference (e.g. call log screenshot)"
                  className="cyber-input"
                />
              </div>

              <textarea
                required
                minLength={5}
                rows={2}
                value={inc.description}
                onChange={(e) => updateIncident(idx, "description", e.target.value)}
                placeholder="Brief factual description of the unsolicited call..."
                className="cyber-input"
              />
            </div>
          ))}
        </div>

        <button type="submit" disabled={loading} className="cyber-btn-primary">
          <FileText className="w-4 h-4" />
          {loading ? "Generating Package..." : "Generate Complaint Package"}
        </button>
      </form>

      {/* Output Package */}
      {result && (
        <div className="space-y-5">
          <div className="cyber-card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h2 className="text-base font-bold text-white">{result.operator_display_name}</h2>
              <p className="text-xs text-slate-400 mt-0.5">Ready for your review and manual submission.</p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button onClick={copyEmail} className="cyber-btn-secondary text-xs">
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? "Copied Email" : "Copy Email Draft"}
              </button>
              <button onClick={() => handleDownload("csv")} className="cyber-btn-secondary text-xs">
                <Download className="w-3.5 h-3.5 text-cyan-400" /> Download CSV
              </button>
              <button onClick={() => handleDownload("pdf")} className="cyber-btn-primary text-xs">
                <Download className="w-3.5 h-3.5" /> Download PDF Report
              </button>
            </div>
          </div>

          {/* 7-Day Window Assessment */}
          <div className="cyber-card p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">TRAI 7-Day Reporting Window Assessment</h3>
            <div className="space-y-2">
              {result.window_assessments.map((w, i) => (
                <div
                  key={i}
                  className={`p-3 rounded-lg border text-xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 ${
                    w.eligibility === "actionable_complaint"
                      ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-200"
                      : "bg-amber-500/10 border-amber-500/30 text-amber-200"
                  }`}
                >
                  <span className="font-mono font-semibold">{w.normalized_number}</span>
                  <span>{w.note}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Email Draft */}
          <div className="cyber-card p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">Formal Email / Letter Draft</h3>
            <div className="text-xs font-mono text-cyan-300 bg-cyber-950 p-2.5 rounded-lg border border-slate-800">
              Subject: {result.email_subject}
            </div>
            <pre className="text-xs text-slate-200 bg-cyber-950 p-4 rounded-lg border border-slate-800 whitespace-pre-wrap font-mono leading-relaxed overflow-x-auto">
              {result.email_body}
            </pre>
          </div>

          {/* Channels + Evidence + Regulatory Notes */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="cyber-card p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">Official Filing Channels & Evidence List</h3>
              <ul className="list-disc pl-5 text-xs text-slate-300 space-y-1.5">
                {result.filing_channels.map((c, idx) => (
                  <li key={idx}>{c}</li>
                ))}
              </ul>
              <div className="pt-3 border-t border-slate-800">
                <div className="text-xs font-semibold text-cyan-300 mb-2">Evidence Checklist</div>
                <ul className="list-disc pl-5 text-xs text-slate-300 space-y-1.5">
                  {result.evidence_list.map((ev, idx) => (
                    <li key={idx}>{ev}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="cyber-card p-5 space-y-3">
              <h3 className="text-sm font-semibold text-white">Current Regulatory Guidance (TCCCPR)</h3>
              <ul className="list-disc pl-5 text-xs text-slate-300 space-y-2 leading-relaxed">
                {result.regulatory_guidance.map((g, idx) => (
                  <li key={idx}>{g}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
