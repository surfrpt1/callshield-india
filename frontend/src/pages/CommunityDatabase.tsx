import React, { useEffect, useState } from "react";
import { Database, Search } from "lucide-react";
import { apiRequest } from "../lib/api";
import { CATEGORY_LABELS, type CommunityNumberSummary } from "../types";
import { CategoryBadge, DemoBadge, VerificationBadge } from "../components/StatusBadge";

interface CommunityDatabaseProps {
  onLookupNumber: (num: string) => void;
}

export const CommunityDatabase: React.FC<CommunityDatabaseProps> = ({ onLookupNumber }) => {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [includeDemo, setIncludeDemo] = useState(true);
  const [items, setItems] = useState<CommunityNumberSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const loadData = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (category !== "all") params.set("category", category);
    if (statusFilter !== "all") params.set("verification_status", statusFilter);
    params.set("include_demo", String(includeDemo));
    apiRequest<CommunityNumberSummary[]>(`/api/numbers/community?${params.toString()}`)
      .then(setItems)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, [category, statusFilter, includeDemo]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Community Intelligence Database</h1>
          <p className="text-sm text-slate-400 mt-1">
            Aggregated, privacy-screened spam intelligence. Click any number to inspect explainable score factors or
            file a dispute.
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

      {/* Filters */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          loadData();
        }}
        className="cyber-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search digits..."
            className="cyber-input pl-9 font-mono"
          />
        </div>
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="cyber-input">
          <option value="all">All Categories</option>
          {Object.entries(CATEGORY_LABELS).map(([k, label]) => (
            <option key={k} value={k}>
              {label}
            </option>
          ))}
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="cyber-input">
          <option value="all">All Verification States</option>
          <option value="verified_spam">Verified Spam Pattern</option>
          <option value="community_corroborated">Community Corroborated</option>
          <option value="unverified_allegation">Unverified Allegation</option>
          <option value="under_dispute">Under Dispute</option>
        </select>
        <button type="submit" className="cyber-btn-primary text-xs">
          Filter Database
        </button>
      </form>

      {/* Table */}
      <div className="cyber-card overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-slate-400">Querying community intelligence...</div>
        ) : items.length === 0 ? (
          <div className="p-10 text-center space-y-2">
            <Database className="w-8 h-8 text-slate-600 mx-auto" />
            <p className="text-sm text-slate-400">No community records match your filter criteria.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-cyber-950/90 text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="px-4 py-3">Number</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Reports</th>
                  <th className="px-4 py-3 text-right">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/80">
                {items.map((item) => (
                  <tr
                    key={item.normalized_number}
                    onClick={() => onLookupNumber(item.normalized_number)}
                    className="hover:bg-slate-800/40 cursor-pointer transition"
                  >
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-semibold text-cyan-300">{item.display_number}</span>
                        {item.is_demo && <DemoBadge />}
                      </div>
                      <div className="text-[11px] text-slate-500 font-mono">{item.number_type}</div>
                    </td>
                    <td className="px-4 py-3">
                      <CategoryBadge category={item.primary_category} />
                    </td>
                    <td className="px-4 py-3">
                      <VerificationBadge status={item.verification_status} />
                    </td>
                    <td className="px-4 py-3 text-right font-mono text-slate-200">
                      {item.total_reports}{" "}
                      <span className="text-xs text-slate-500">({item.unique_reporters} uniq)</span>
                    </td>
                    <td className="px-4 py-3 text-right font-mono font-bold text-white">
                      {item.confidence_score}/100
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
