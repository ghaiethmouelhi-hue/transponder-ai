const BASE = "/api";

export async function api<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, opts && {
    ...opts,
    headers: {
      ...(opts.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(opts.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch { /* no body */ }
    throw new Error(detail);
  }
  return res.json();
}

export function download(path: string) {
  const a = document.createElement("a");
  a.href = "/api" + path;
  a.click();
}

export const RISK_ORDER = ["Critical", "High Risk", "Medium Risk", "Low Risk", "Normal"] as const;
export type Risk = (typeof RISK_ORDER)[number];

export interface DashboardKpis {
  total: number; normal: number; anomalies: number; suspects: number; critical: number;
  high_risk: number; total_resets: number; anomaly_rate: number;
  invalid: number; segments: number; health_score: number;
}

export interface DashboardData {
  kpis: DashboardKpis;
  risk_distribution: { level: Risk; count: number }[];
  voltage_dist: { bin: string; count: number }[];
  energy_dist: { bin: string; count: number }[];
  segments: { segment_id: string; transponders: number; anomalies: number; no_ack: number; retrans: number; voltage: number }[];
  top10: { transponder_id: string; segment_id: string; risk_score: number; risk_level: Risk }[];
  top_resets: { transponder_id: string; segment_id: string; resets: number; risk_level: Risk }[];
  anomaly_types: { type: string; count: number }[];
  timeline: { month: string; [k: string]: number | string }[];
  thresholds: Record<string, any>;
  health_method: string;
}

export interface Transponder {
  transponder_id: string;
  segment_id: string;
  segment_pos: string;
  battery_voltage: number | null;
  energy_mah: number | null;
  events: number | null;
  no_ack_events: number | null;
  timing_packets: number | null;
  resets: number | null;
  retransmissions: number | null;
  anomaly_score: number | null;
  risk_score: number | null;
  risk_level: Risk;
}

export interface Factor { feature: string; weight: number }
export interface Diag {
  code: string;
  statistical_justification: string;
  diagnostic: string;
  solution: string;
  severity: string;
}

export interface TransponderDetail {
  device: Record<string, string | null>;
  lifecycle: Record<string, number | null>;
  rule_flags: Record<string, boolean>;
  active_rules: string[];
  feature_contribution: Factor[];
  diagnostics: Diag[];
  similar: { transponder_id: string; segment_pos: string; energy_mah: number; battery_voltage: number; no_ack_events: number; retransmissions: number; risk_score: number | null }[];
  fleet: { battery_median: number; energy_median: number; no_ack_ratio_mean: number };
  thresholds: Record<string, any>;
  scientific_note: string;
}

export interface ModelInfo {
  status: string;
  contamination: number;
  trained_at: string;
  n_train: number;
  n_test_holdout: number;
  n_excluded: number;
  n_features: number;
  features: string[];
  thresholds: Record<string, any>;
  stability: {
    holdout_anomaly_rate: number;
    kfold_mean_anomaly_rate: number;
    kfold_std_anomaly_rate: number;
    kfold_mean_decision_score: number;
    kfold_std_decision_score: number;
  };
  risk_bands: { q70: number; q85: number; q95: number };
  note: string;
}

export const RISK_COLORS: Record<Risk, string> = {
  Normal: "#16a34a",
  "Low Risk": "#2563eb",
  "Medium Risk": "#ea580c",
  "High Risk": "#dc2626",
  Critical: "#7f1d1d",
};

export const SEVERITY_COLORS: Record<string, string> = {
  Normal: "#16a34a", "Low Risk": "#2563eb", "Medium Risk": "#ea580c",
  "High Risk": "#dc2626", Critical: "#7f1d1d",
};

// ------------------------------------------------- operations research (MILP)
export interface OptParams {
  horizon_days: number; technicians: number; hours_per_day_per_tech: number;
  budget: number; max_candidates: number;
}
export interface OptKpis {
  candidates: number; selected: number; coverage_pct: number;
  priority_total: number; priority_covered: number; priority_covered_pct: number;
  total_hours: number; capacity_hours: number; hours_util_pct: number;
  total_cost: number; budget: number; budget_util_pct: number;
}
export interface OptItem {
  transponder_id: string; segment_id: string; segment_pos: string;
  risk_level: Risk; risk_score: number; priority: number;
  duration_h: number; cost: number; deadline: number; diagnostic: string;
  day: number; date: string; day_index: number;
}
export interface OptDay {
  day: number; date: string; devices: number; hours: number;
  capacity_hours: number; utilization_pct: number;
}
export interface OptConstraints {
  defaults: OptParams;
  risk_meta: Record<string, { duration_h: number; cost: number; due: number; bonus: number }>;
  available: { candidates: number; by_level: Record<string, number> };
}
export interface OptResult {
  params: OptParams;
  solver: { name: string; status: string; objective: number; variables: number; constraints: number };
  kpis: OptKpis;
  baseline: OptKpis;
  improvement: { selected_gain: number; priority_points_gain: number };
  per_day: OptDay[];
  schedule: OptItem[];
}

export function getOptimizeConstraints() {
  return api<OptConstraints>("/optimize/constraints");
}
export function optimizeSchedule(body: Partial<OptParams>) {
  return api<OptResult>("/optimize/schedule", { method: "POST", body: JSON.stringify(body) });
}
