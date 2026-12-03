import { ReactNode, useEffect, useState } from "react";
import { ChevronUp, ChevronDown, Play, RefreshCcw } from "lucide-react";
import { Risk, RISK_COLORS } from "../api";

export function Card({ children, className = "", hover }: { children: ReactNode; className?: string; hover?: boolean }) {
  return (
    <div className={`glass fade-in p-5 ${hover ? "group hover:border-cyan-400/40 group-hover:shadow-[0_0_30px_rgba(34,211,238,.10)]" : ""} ${className}`}>
      {children}
    </div>
  );
}

export function StatCard({ label, value, icon: Icon, trend, accent = "cyan", sub }: {
  label: string; value: ReactNode; icon: React.ComponentType<any>; trend?: { up: boolean; pct: number }; accent?: "cyan" | "green" | "orange" | "red" | "amber"; sub?: string
}) {
  const colors = {
    cyan: "text-cyan-400", green: "text-emerald-400", orange: "text-orange-400",
    red: "text-red-400", amber: "text-amber-400",
  } as const;
  return (
    <Card className="flex flex-col h-full min-h-[120px]">
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className={`rounded-xl bg-white/5 p-3 ${colors[accent]} glow-accent`}><Icon size={20} /></div>
        <div className="text-right">
          <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">{label}</div>
          <div className="text-3xl font-bold tracking-tight tabular-nums">{value}</div>
          {sub && <div className="text-xs text-slate-500">{sub}</div>}
        </div>
      </div>
      {trend && (
        <div className="mt-auto pt-3 border-t border-white/5 flex items-center gap-1.5">
          {trend.up ? <ChevronUp size={13} className="text-emerald-400" /> : <ChevronDown size={13} className="text-red-400" />}
          <span className={`text-xs font-medium ${trend.up ? "text-emerald-400" : "text-red-400"}`}>{trend.pct}%</span>
          <span className="text-xs text-slate-500">vs période précédente</span>
        </div>
      )}
    </Card>
  );
}

export function RiskBadge({ level, small = false }: { level: Risk | string; small?: boolean }) {
  const color = RISK_COLORS[level as Risk] || "#94a3b8";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-medium ${small ? "px-2 py-0.5 text-[10px]" : "px-2.5 py-1 text-xs"}`}
      style={{ color, borderColor: color + "55", background: color + "14" }}
    >
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: color }} />
      {level}
    </span>
  );
}

export function SeverityBadge({ level }: { level: string }) {
  const map: Record<string, { color: string; bg: string; border: string; label: string }> = {
    Normal: { color: "#22c55e", bg: "#22c55e14", border: "#22c55e33", label: "Normal" },
    "Low Risk": { color: "#3b82f6", bg: "#3b82f614", border: "#3b82f633", label: "Faible" },
    "Medium Risk": { color: "#f59e0c", bg: "#f59e0c14", border: "#f59e0c33", label: "Moyen" },
    "High Risk": { color: "#ef4444", bg: "#ef444414", border: "#ef444433", label: "Élevé" },
    Critical: { color: "#7f1d1c", bg: "#7f1d1c14", border: "#7f1d1c33", label: "Critique" },
  };
  const m = map[level] || map.Normal;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md border font-medium px-2 py-0.5 text-[10px]`}
      style={{ color: m.color, borderColor: m.border, background: m.bg }}>
      <span className="h-1.5 w-1.5 rounded-full animate-pulse" style={{ background: m.color }} />
      {m.label}
    </span>
  );
}

export function StatisticalBadge({ label, value, threshold, kind }: {
  label: string; value: number | null; threshold: number; kind: "low" | "high"
}) {
  const ok = kind === "low" ? (value ?? 0) >= threshold : (value ?? 0) <= threshold;
  return (
    <span className={`inline-flex items-center gap-2 rounded-md border px-2 py-0.5 text-[10px] ${
      ok ? "border-#22c55e/40 bg-#22c55e/20 text-#22c55e"
                          : "border-#ef4444/40 bg-#ef4444/20 text-#ef4444"}`}>
      <span className="h-1.5 w-1.5 rounded-full" style={{ background: ok ? "#22c55e" : "#ef4444" }} />
      {label}: <span className="tabular-nums">{value == null ? "—" : value}</span>
      <span className="text-[10px] opacity-60">{kind === "low" ? `≥ ${threshold}` : `≤ ${threshold}`}</span>
    </span>
  );
}

export function Button({ children, onClick, variant = "primary", disabled, loading, className = "" }: {
  children: ReactNode; onClick?: () => void; variant?: "primary" | "ghost" | "danger"; disabled?: boolean; loading?: boolean; className?: string;
}) {
  const styles = {
    primary: "bg-gradient-to-r from-cyan-500 to-blue-600 text-white hover:from-cyan-400 hover:to-blue-500 font-semibold shadow-lg shadow-cyan-950/20",
    ghost: "border border-white/15 text-slate-200 hover:border-cyan-400/50 hover:text-cyan-300 hover:bg-white/5",
    danger: "bg-red-500/80 text-white hover:bg-red-500 font-semibold",
  } as const;
  return (
    <button
      onClick={onClick} disabled={disabled || loading}
      className={`rounded-xl px-4 py-2.5 text-sm transition-all disabled:opacity-50 disabled:cursor-not-allowed inline-flex items-center gap-2 ${styles[variant]} ${className}`}
    >
      {loading && <RefreshCcw size={14} className="animate-spin" />}
      {!loading && children}
    </button>
  );
}

export function SectionTitle({ children, hint }: { children: ReactNode; hint?: string }) {
  return (
    <div className="mb-3 flex items-baseline gap-3">
      <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-300">{children}</h3>
      {hint && <span className="text-xs text-slate-500">{hint}</span>}
    </div>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300 shadow-lg">{message}</div>;
}

export function Notify({ message, kind }: { message: string; kind: "success" | "info" }) {
  return (
    <div className={`rounded-xl border px-4 py-3 text-sm ${
      kind === "success" ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300 shadow-lg"
                          : "border-cyan-500/30 bg-cyan-500/10 text-cyan-200 shadow-lg"}`}>
      {message}
    </div>
  );
}

export function Skeleton({ h = "1rem", className = "" }: { h?: string; className?: string }) {
  return <div className={`skeleton ${className}`} style={{ height: h }} />;
}

export function SkeletonCards({ n = 6 }: { n?: number }) {
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-6">
      {Array.from({ length: n }).map((_, i) => <Skeleton key={i} h="5.5rem" />)}
    </div>
  );
}

export function SkeletonRows({ n = 4 }: { n?: number }) {
  return (
    <div className="space-y-2">
      {Array.from({ length: n }).map((_, i) => (
        <div key={i} className="flex items-center gap-3">
          <Skeleton h="16px" className="w-32" />
          <Skeleton h="14px" className="w-48 flex-1" />
          <Skeleton h="12px" className="w-20" />
        </div>
      ))}
    </div>
  );
}

export function StatTrend({ value, label }: { value: number; label: string }) {
  const up = value >= 50;
  return (
    <div className="flex items-center gap-1.5 text-xs">
      {up ? <ChevronUp size={12} className="text-emerald-400" /> : <ChevronDown size={12} className="text-red-400" />}
      <span className={`font-medium ${up ? "text-emerald-400" : "text-red-400"}`}>{value.toFixed(0)}%</span>
      <span className="text-xs text-slate-500">{label}</span>
    </div>
  );
}

export function EmptyState({ title, hint, icon }: { title: string; hint?: string; icon: React.ReactNode }) {
  return (
    <div className="glass p-12 text-center flex flex-col items-center gap-4">
      <div className="rounded-md bg-white/5 p-4 text-slate-500">{icon}</div>
      <h3 className="font-semibold text-slate-200">{title}</h3>
      {hint && <p className="text-sm text-slate-500 max-w-md">{hint}</p>}
    </div>
  );
}

export function PlayButton({ onClick, children, disabled }: { onClick: () => void; children: ReactNode; disabled?: boolean }) {
  return (
    <button onClick={onClick} disabled={disabled}
      className={`flex items-center gap-2 rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-5 py-3 text-sm font-semibold text-cyan-300 hover:bg-cyan-500/20 hover:border-cyan-400 transition-all ${disabled ? "opacity-50 cursor-not-allowed" : ""}`}>
      <Play size={18} className="text-cyan-400" />
      {children}
    </button>
  );
}

export function ProgressRing({ pct, label }: { pct: number; label: string }) {
  const size = 64;
  const stroke = 6;
  const radius = 22;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - pct / 100);
  const color = pct >= 70 ? "#ef4444" : pct >= 45 ? "#f59e0c" : "#22c55e";
  return (
    <div className={`relative w-[${size}px] h-[${size}px] mx-auto flex flex-col items-center justify-center`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="transform -rotate-90">
        <circle cx={radius} cy={radius} r={radius} stroke="#1e293b" strokeWidth={stroke} fill="none" />
        <circle cx={radius} cy={radius} r={radius} stroke={color} strokeWidth={stroke} fill="none"
          strokeLinecap="round" style={{ strokeDasharray: circumference, strokeDashoffset: offset, transition: "stroke-dashoffset 0.6s ease" }} />
      </svg>
      <div className="text-xl font-bold tabular-nums text-slate-100">{pct.toFixed(0)}%</div>
      <div className="text-[11px] text-slate-500">{label}</div>
    </div>
  );
}

export function ConfirmedAction({ children, onConfirm, label = "Confirmer" }: {
  children: ReactNode; onConfirm: () => void; label?: string;
}) {
  const [armed, setArmed] = useState(false);
  return (
    <div className="relative inline-block">
      {armed ? (
        <div className="absolute bottom-full mb-2 left-1/2 -translate-x-1/2 flex gap-2 z-10">
          <Button variant="ghost" onClick={() => { setArmed(false); }}><span className="text-[10px]">Annuler</span></Button>
          <Button variant="danger" onClick={() => { setArmed(false); onConfirm(); }}>{label}</Button>
        </div>
      ) : (
        children
      )}
      <button onMouseEnter={() => setArmed(true)} onMouseLeave={() => setArmed(false)}
        className="relative opacity-100 transition">{children}</button>
      {armed && <div className="absolute top-full mt-1 left-1/2 -translate-x-1/2 text-[10px] text-red-400 whitespace-nowrap">Cliquez à nouveau pour confirmer</div>}
    </div>
  );
}

function Xsmall({ size }: { size?: number }) { return <svg xmlns="http://www.w3.org/2000/svg" width={size ?? 13} height={size ?? 13} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" /></svg>; }
