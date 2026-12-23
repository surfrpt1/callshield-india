import React, { useEffect, useState } from "react";
import { Download, Lock, Plus, Search, Trash2, Upload } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { apiDownloadBlob, apiRequest, ApiError } from "../lib/api";
import { CATEGORY_LABELS, type CallCategory, type PersonalCallRecord } from "../types";
import { CategoryBadge } from "../components/StatusBadge";

interface CallHistoryProps {
  onOpenAuth: () => void;
  onStartComplaint: (number: string) => void;
}

export const CallHistory: React.FC<CallHistoryProps> = ({ onOpenAuth, onStartComplaint }) => {
  const { user } = useAuth();
  const [records, setRecords] = useState<PersonalCallRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [infoMsg, setInfoMsg] = useState("");

  // Filters
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  // Add form
  const nowLocal = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  const [phoneNumber, setPhoneNumber] = useState("");
  const [callTimestamp, setCallTimestamp] = useState(nowLocal);
  const [duration, setDuration] = useState("0");
  const [category, setCategory] = useState<CallCategory>("unknown");
  const [callerIdLabel, setCallerIdLabel] = useState("");
  const [notes, setNotes] = useState("");
  const [adding, setAdding] = useState(false);

  const loadRecords = async () => {
    if (!user) return;
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (categoryFilter !== "all") params.set("category", categoryFilter);
      if (dateFrom) params.set("date_from", dateFrom);
      if (dateTo) params.set("date_to", dateTo);
      const res = await apiRequest<PersonalCallRecord[]>(`/api/call-history?${params.toString()}`);
      setRecords(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load personal call history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecords();
  }, [user, categoryFilter, dateFrom, dateTo]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setAdding(true);
    setError("");
    setInfoMsg("");
    try {
      await apiRequest("/api/call-history", {
        method: "POST",
        body: JSON.stringify({
          phone_number: phoneNumber,
          call_timestamp: new Date(callTimestamp).toISOString(),
          duration_seconds: Number(duration) || 0,
          category,
          caller_id_label: callerIdLabel.trim() || null,
          notes,
        }),
      });
      setPhoneNumber("");
      setCallerIdLabel("");
      setNotes("");
      setDuration("0");
      setInfoMsg("Private call record saved.");
      await loadRecords();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save call record.");
    } finally {
      setAdding(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await apiRequest(`/api/call-history/${id}`, { method: "DELETE" });
      setRecords((prev) => prev.filter((r) => r.id !== id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete record.");
    }
  };

  const handleCsvImport = async (file: File) => {
    setError("");
    setInfoMsg("");
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await apiRequest<{ imported: number; skipped: number; errors: string[] }>(
        "/api/call-history/import-csv",
        { method: "POST", body: form }
      );
      setInfoMsg(`CSV import complete: ${res.imported} imported, ${res.skipped} skipped.`);
      await loadRecords();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "CSV import failed.");
    }
  };

  const handleExportCsv = async () => {
    try {
      await apiDownloadBlob("/api/call-history/export-csv", {}, "callshield_personal_call_history.csv");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "CSV export failed.");
    }
  };

  if (!user) {
    return (
      <div className="max-w-xl mx-auto cyber-card p-8 text-center space-y-4 mt-8">
        <div className="w-12 h-12 rounded-2xl bg-cyan-500/15 border border-cyan-500/40 text-cyan-400 flex items-center justify-center mx-auto">
          <Lock className="w-6 h-6" />
        </div>
        <h1 className="text-xl font-bold text-white">Private Personal Call Records</h1>
        <p className="text-sm text-slate-400">
          Your personal call logs are strictly isolated from the public community database. Sign in or create a minimal
          account to manually log calls, import CSV records, and export your personal evidence archive.
        </p>
        <p className="text-xs text-slate-500">
          Note: Web browsers cannot read your device&apos;s native phone call log directly due to OS privacy protections.
        </p>
        <button onClick={onOpenAuth} className="cyber-btn-primary">
          Sign In / Create Account
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Personal Call History</h1>
          <p className="text-sm text-slate-400 mt-1">
            Strictly private to <span className="text-emerald-300 font-medium">{user.username}</span>. Never visible to
            other users or public searches.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <label className="cyber-btn-secondary text-xs cursor-pointer">
            <Upload className="w-3.5 h-3.5 text-cyan-400" /> Import CSV
            <input
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleCsvImport(f);
                e.target.value = "";
              }}
            />
          </label>
          <button onClick={handleExportCsv} className="cyber-btn-secondary text-xs">
            <Download className="w-3.5 h-3.5 text-emerald-400" /> Export CSV
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{error}</div>
      )}
      {infoMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-xs text-emerald-200">
          {infoMsg}
        </div>
      )}

      {/* Manual Add Form */}
      <form onSubmit={handleAdd} className="cyber-card p-5 space-y-4">
        <h2 className="text-sm font-semibold text-white flex items-center gap-2">
          <Plus className="w-4 h-4 text-cyan-400" /> Log a Call Manually
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <input
            type="text"
            required
            value={phoneNumber}
            onChange={(e) => setPhoneNumber(e.target.value)}
            placeholder="Phone number (+91...)"
            className="cyber-input font-mono"
          />
          <input
            type="datetime-local"
            required
            value={callTimestamp}
            onChange={(e) => setCallTimestamp(e.target.value)}
            className="cyber-input"
          />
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
          <input
            type="number"
            min={0}
            value={duration}
            onChange={(e) => setDuration(e.target.value)}
            placeholder="Duration (sec)"
            className="cyber-input"
          />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            type="text"
            value={callerIdLabel}
            onChange={(e) => setCallerIdLabel(e.target.value)}
            placeholder="Caller-ID label (optional)"
            className="cyber-input"
          />
          <input
            type="text"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Private notes (e.g. dropped after 3 sec)"
            className="cyber-input sm:col-span-2"
          />
        </div>
        <div className="flex items-center justify-between text-[11px] text-slate-500">
          <span>CSV columns supported: phone_number, call_timestamp, duration_seconds, category, caller_id_label, notes</span>
          <button type="submit" disabled={adding} className="cyber-btn-primary text-xs">
            {adding ? "Saving..." : "Save Record"}
          </button>
        </div>
      </form>

      {/* Filters */}
      <div className="cyber-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-center">
        <div className="relative lg:col-span-2">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && loadRecords()}
            placeholder="Search number, label, or notes..."
            className="cyber-input pl-9"
          />
        </div>
        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="cyber-input"
        >
          <option value="all">All Categories</option>
          {Object.entries(CATEGORY_LABELS).map(([k, label]) => (
            <option key={k} value={k}>
              {label}
            </option>
          ))}
        </select>
        <input
          type="date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          className="cyber-input"
          aria-label="Filter from date"
        />
        <div className="flex gap-2">
          <input
            type="date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            className="cyber-input"
            aria-label="Filter to date"
          />
          <button onClick={loadRecords} className="cyber-btn-secondary text-xs shrink-0">
            Go
          </button>
        </div>
      </div>

      {/* Records List */}
      <div className="cyber-card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Loading private call log...</div>
        ) : records.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-400">
            No personal call records match your filters. Add one above or import a CSV file.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-cyber-950/90 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="px-4 py-3">Number</th>
                  <th className="px-4 py-3">Date & Time</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Notes</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-800/30">
                    <td className="px-4 py-3">
                      <div className="font-mono font-semibold text-cyan-300">{r.display_number}</div>
                      {r.caller_id_label && <div className="text-[11px] text-slate-400">{r.caller_id_label}</div>}
                    </td>
                    <td className="px-4 py-3 text-xs font-mono text-slate-300">
                      {new Date(r.call_timestamp).toLocaleString("en-IN")}
                      <div className="text-[11px] text-slate-500">{r.duration_seconds}s</div>
                    </td>
                    <td className="px-4 py-3">
                      <CategoryBadge category={r.category} />
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-300 max-w-xs truncate">{r.notes || "—"}</td>
                    <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                      <button
                        onClick={() => onStartComplaint(r.normalized_number)}
                        className="text-xs text-amber-300 hover:text-amber-200 font-medium"
                      >
                        Complaint
                      </button>
                      <button
                        onClick={() => handleDelete(r.id)}
                        className="p-1 text-slate-400 hover:text-rose-400 inline-flex"
                        aria-label="Delete call record"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
