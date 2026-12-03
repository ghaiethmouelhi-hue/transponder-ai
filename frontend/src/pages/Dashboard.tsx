import { useEffect, useState } from "react";
import { RefreshCcw, Activity, ShieldCheck, AlertTriangle, Gauge, Wrench, Clock } from "lucide-react";
import {
  BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, Tooltip, ResponsiveContainer,
  LineChart, Line, CartesianGrid, ReferenceLine,
} from "recharts";
import { api, DashboardData, download, RISK_COLORS } from "../api";
import { useLang } from "../i18n";
import { Card, StatCard, RiskBadge, SectionTitle, ErrorNote, EmptyState, ProgressRing, Notify, StatisticalBadge } from "../components/Ui";

type RiskOrder = "Critical" | "High Risk" | "Medium Risk" | "Low Risk" | "Normal";
const ORDER: RiskOrder[] = ["Critical", "High Risk", "Medium Risk", "Low Risk", "Normal"];

export default function Dashboard() {
  const { t, lang } = useLang();
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<DashboardData>("/dashboard").then((d) => { setData(d); })
      .catch((e) => setError(String(e.message || e)));
  }, []);

  const refresh = () => {
    api<DashboardData>("/dashboard").then((d) => { setData(d); setError(""); })
      .catch((e) => setError(String(e.message || e)));
  };

  if (error) return <ErrorNote message={error} />;
  if (!data) return (
    <div className="flex flex-col items-center justify-center h-64 space-y-3">
      <Clock className="text-cyan-400 animate-spin" size={32} />
      <span className="text-slate-500">{t("loading")}</span>
    </div>
  );

  const k = data.kpis;
  const pie = data.risk_distribution.filter((r) => r.count > 0);

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
            <Gauge className="text-cyan-400" /> {t("dashboard")}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            {data.thresholds?.battery_low != null
              ? `Seuil batterie (IQR fence): ${data.thresholds.battery_low.toFixed(3)} V · Seuil resets (95e pct): ${data.thresholds.resets_high} · ${t("health_method")}`
              : t("health_method")}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={refresh}
            className="btn-ghost">
            <RefreshCcw size={14} /> {t("refresh")}
          </button>
          <button onClick={() => download("/report/pdf")}
            className="btn-ghost">
            <Wrench size={14} /> PDF
          </button>
        </div>
      </header>

      <div className="grid gap-4 lg:grid-cols-6">
        <StatCard label={t("total")} value={k.total.toLocaleString()} icon={Activity} accent="cyan" />
        <StatCard label={t("normal")} value={k.normal} icon={ShieldCheck} accent="green" />
        <StatCard label={t("suspects")} value={k.suspects} icon={AlertTriangle} accent="orange" />
        <StatCard label={t("critical")} value={k.critical} icon={AlertTriangle} accent="red" />
        <StatCard label={t("totalResets")} value={k.total_resets} icon={Activity} accent="amber" />
        <StatCard label={t("anomalyRate")} value={`${k.anomaly_rate}%`} icon={ShieldCheck} accent="red" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="flex flex-col items-center text-center p-6 surface shadow-sm">
          <SectionTitle hint="Score global du parc (pondération des risques)">{t("health")}</SectionTitle>
          <ProgressRing pct={k.health_score} label="/ 100" />
        </Card>

        <Card>
          <SectionTitle>{t("riskDistribution")}</SectionTitle>
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie data={pie} dataKey="count" nameKey="level" innerRadius={70} outerRadius={95} paddingAngle={2}>
                {pie.map((r) => <Cell key={r.level} fill={RISK_COLORS[r.level as RiskOrder]} />)}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
          <div className="mt-3 flex flex-wrap justify-center gap-3 text-xs">
            {data.risk_distribution.map((r) => (
              <span key={r.level} className="inline-flex items-center gap-1 text-slate-500">
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: RISK_COLORS[r.level as RiskOrder] }} />
                {r.level} <span className="text-slate-200 font-medium">{r.count}</span>
              </span>
            ))}
          </div>
        </Card>

        <Card>
          <SectionTitle>{t("batteryDist")}</SectionTitle>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={data.voltage_dist}>
              <CartesianGrid strokeDasharray="1 1" stroke="#27272a" vertical={false} />
              <XAxis dataKey="bin" tick={{ fill: "#71717a", fontSize: 9 }} angle={-35} textAnchor="end" interval={0} />
              <YAxis tick={{ fill: "#71717a", fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#3b82f6" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <SectionTitle>{t("energyDist")}</SectionTitle>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={data.energy_dist}>
              <CartesianGrid strokeDasharray="1 1" stroke="#27272a" vertical={false} />
              <XAxis dataKey="bin" tick={{ fill: "#71717a", fontSize: 9 }} angle={-35} textAnchor="end" interval={0} />
              <YAxis tick={{ fill: "#71717a", fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="count" fill="#22c55e" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card>
          <SectionTitle>{t("timeline")}</SectionTitle>
          {data.timeline.length === 0 ? (
            <EmptyState title={t("none")} hint="Aucune donnée temporelle disponible" icon={<Activity size={22} />} />
          ) : (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={data.timeline}>
                <CartesianGrid strokeDasharray="1 1" stroke="#27272a" vertical={false} />
                <XAxis dataKey="month" tick={{ fill: "#71717a", fontSize: 9 }} angle={-35} textAnchor="end" />
                <YAxis type="number" tick={{ fill: "#71717a", fontSize: 10 }} />
                <Tooltip />
                {ORDER.filter((l) => data.timeline.some((r) => Number(r[l] ?? 0) > 0)).map((l, i) => (
                  <Line key={l} type="linear" dataKey={l} stroke={RISK_COLORS[l]} strokeWidth={2} dot={false} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <SectionTitle>{t("top10")}</SectionTitle>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10 bg-white/5 text-[10px] uppercase tracking-[0.05em] text-slate-500">
                  <th className="px-3 py-2.5 text-left font-medium">{t("transponderId")}</th>
                  <th className="px-3 py-2.5 text-left font-medium">Segment</th>
                  <th className="px-3 py-2.5 text-right font-medium">{t("anomaly")}</th>
                  <th className="px-3 py-2.5 text-right font-medium">{t("risk")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {data.top10.map((d) => (
                  <tr key={d.transponder_id} className="hover:bg-white/5 transition-colors">
                    <td className="px-3 py-2 id-mono text-cyan-300">{d.transponder_id}</td>
                    <td className="px-3 py-2 text-slate-300">{d.segment_id}</td>
                    <td className="px-3 py-2 text-right mono">{d.risk_score?.toFixed(0)}</td>
                    <td className="px-3 py-2 text-right"><RiskBadge level={d.risk_level} small /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <SectionTitle>{t("topResets")}</SectionTitle>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10 bg-white/5 text-[10px] uppercase tracking-[0.05em] text-slate-500">
                  <th className="px-3 py-2.5 text-left font-medium">{t("transponderId")}</th>
                  <th className="px-3 py-2.5 text-left font-medium">Segment</th>
                  <th className="px-3 py-2.5 text-right font-medium">{t("resets")}</th>
                  <th className="px-3 py-2.5 text-right font-medium">{t("risk")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {data.top_resets.map((d) => (
                  <tr key={d.transponder_id} className="hover:bg-white/5 transition-colors">
                    <td className="px-3 py-2 id-mono text-cyan-300">{d.transponder_id}</td>
                    <td className="px-3 py-2 text-slate-300">{d.segment_id}</td>
                    <td className="px-3 py-2 text-right mono font-medium">{d.resets}</td>
                    <td className="px-3 py-2 text-right"><RiskBadge level={d.risk_level} small /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <SectionTitle>{t("anomalyTypes")}</SectionTitle>
          {data.anomaly_types.length === 0 ? (
            <div className="h-32 flex items-center justify-center text-sm text-slate-500">Aucune anomalie typée</div>
          ) : (
            <div className="space-y-2">
              {data.anomaly_types.map((a) => {
                const total = data.anomaly_types.reduce((s, x) => s + x.count, 0);
                const pct = total ? (a.count / total * 100) : 0;
                return (
                  <div key={a.type} className="flex items-center justify-between gap-3 border-b border-white/5 pb-2 pt-2">
                    <span className="text-xs text-slate-300">{a.type}</span>
                    <div className="text-right">
                      <div className="flex items-baseline gap-1 text-xs">
                        <span className="tabular-nums font-medium">{a.count}</span>
                        <span className="text-slate-500">({pct.toFixed(0)}%)</span>
                      </div>
                      <div className="h-1.5 w-24 rounded-full bg-white/5">
                        <div className="h-full rounded-full bg-#3b82f6" style={{ width: `${Math.min(100, pct)}%` }} />
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <SectionTitle>{t("commErrors")}</SectionTitle>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={data.segments.slice(0, 12).sort((a, b) => b.no_ack - a.no_ack)}>
              <CartesianGrid strokeDasharray="1 1" stroke="#27272a" vertical={false} />
              <XAxis dataKey="segment_id" tick={{ fill: "#71717a", fontSize: 9 }} interval={0} angle={-35} textAnchor="end" />
              <YAxis type="number" tick={{ fill: "#71717a", fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="no_ack" fill="#ef4444" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>
    </div>
  );
}
