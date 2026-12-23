export type NavSection =
  | "dashboard"
  | "intelligence"
  | "report"
  | "history"
  | "patterns"
  | "community"
  | "complaints"
  | "settings"
  | "about";

export type CallCategory =
  | "telemarketing"
  | "automated_silent"
  | "suspected_scam"
  | "financial_fraud"
  | "harassment"
  | "unknown";

export const CATEGORY_LABELS: Record<CallCategory, string> = {
  telemarketing: "Telemarketing",
  automated_silent: "Automated / Silent Call",
  suspected_scam: "Suspected Scam",
  financial_fraud: "Financial Fraud Attempt",
  harassment: "Harassment",
  unknown: "Unknown / Unverified",
};

export interface UserProfile {
  id: string;
  username: string;
  email: string | null;
  role: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserProfile;
}

export interface DashboardData {
  include_demo: boolean;
  summary: {
    total_numbers_reported: number;
    live_community_numbers: number;
    demo_sample_numbers: number;
    total_verified_spam: number;
    community_corroborated: number;
    under_dispute: number;
    total_reports: number;
    live_community_reports: number;
    demo_sample_reports: number;
  };
  daily_trends: Array<{
    date: string;
    label: string;
    community_reports: number;
    demo_reports: number;
    total: number;
  }>;
  category_distribution: Array<{ category: string; count: number }>;
  top_reported_numbers: Array<{
    normalized_number: string;
    display_number: string;
    number_type: string;
    total_reports: number;
    unique_reporters: number;
    primary_category: string;
    confidence_score: number;
    verification_status: string;
    is_demo: boolean;
  }>;
  recent_reports: Array<{
    id: string;
    normalized_number: string;
    display_number: string;
    category: string;
    description: string;
    caller_id_label: string | null;
    call_timestamp: string;
    is_demo: boolean;
    created_at: string;
  }>;
  personal_stats: {
    username: string;
    reports_submitted: number;
    private_call_records: number;
  } | null;
}

export interface ScoreFactor {
  rule_id: string;
  label: string;
  points: number;
  max_points: number;
  explanation: string;
}

export interface SpamReportItem {
  id: string;
  normalized_number: string;
  display_number: string;
  call_timestamp: string;
  category: string;
  description: string;
  caller_id_label: string | null;
  has_evidence: boolean;
  moderation_status: string;
  is_demo: boolean;
  created_at: string;
}

export interface DisputeItem {
  id: string;
  reason: string;
  explanation: string;
  status: string;
  created_at: string;
}

export interface NumberIntelligence {
  found: boolean;
  normalized: {
    raw_input: string;
    normalized_number: string;
    display_number: string;
    number_type: string;
    prefix_block: string;
    regulatory_note: string;
  };
  total_reports: number;
  unique_reporters: number;
  primary_category: string;
  category_breakdown: Record<string, number>;
  confidence_score: number;
  verification_status: string;
  status_label: string;
  is_demo: boolean;
  caller_id_labels_observed: string[];
  caller_id_disclaimer: string;
  first_reported_at: string | null;
  last_reported_at: string | null;
  score_factors: ScoreFactor[];
  recurring_patterns: string[];
  recent_reports: SpamReportItem[];
  open_disputes: DisputeItem[];
}

export interface CommunityNumberSummary {
  normalized_number: string;
  display_number: string;
  number_type: string;
  total_reports: number;
  unique_reporters: number;
  primary_category: string;
  confidence_score: number;
  verification_status: string;
  is_demo: boolean;
  last_reported_at: string | null;
}

export interface PatternAnalysisData {
  include_demo: boolean;
  scoring_model: Array<{
    rule_id: string;
    label: string;
    max_points: number;
    description: string;
  }>;
  suspicious_clusters: Array<{
    prefix_block: string;
    number_count: number;
    total_reports: number;
    average_confidence: number;
    dominant_category: string;
    is_demo: boolean;
    numbers: Array<{
      normalized_number: string;
      display_number: string;
      total_reports: number;
      confidence_score: number;
      primary_category: string;
      verification_status: string;
    }>;
  }>;
  silent_call_patterns: Array<{
    normalized_number: string;
    display_number: string;
    total_reports: number;
    unique_reporters: number;
    confidence_score: number;
    verification_status: string;
    is_demo: boolean;
  }>;
  velocity_alerts: Array<{
    normalized_number: string;
    display_number: string;
    reports_last_48h: number;
    primary_category: string;
    confidence_score: number;
    is_demo: boolean;
  }>;
  methodology_note: string;
}

export interface PersonalCallRecord {
  id: string;
  normalized_number: string;
  display_number: string;
  call_timestamp: string;
  duration_seconds: number;
  category: string;
  caller_id_label: string | null;
  notes: string;
  shared_to_community: boolean;
  created_at: string;
}

export interface ComplaintResponse {
  operator: string;
  operator_display_name: string;
  filing_channels: string[];
  regulatory_guidance: string[];
  authorization_notice: string;
  window_assessments: Array<{
    normalized_number: string;
    call_timestamp: string;
    days_elapsed: number;
    eligibility: "actionable_complaint" | "informational_report";
    note: string;
  }>;
  email_subject: string;
  email_body: string;
  complaint_summary: string;
  evidence_list: string[];
  csv_preview: string;
}
