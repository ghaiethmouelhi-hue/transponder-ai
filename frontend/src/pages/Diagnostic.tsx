import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, FileText, BatteryLow, Zap, Signal, RefreshCcw, Repeat, Cpu } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from "recharts";
import { api, TransponderDetail, download } from "../api";
import { useLang } from "../i18n";
import { Card, SectionTitle, Button, EmptyState, StatisticalBadge } from "../components/Ui";

const FEATURE_LABELS: Record<string, string> = {
  energy_mah: "Énergie (mAh)",
  battery_voltage: "Tension (V)",
  no_ack_ratio: "No Ack ratio",
  retrans_ratio: "Retrans ratio",
  resets: "Resets",
  events: "Events",
  timing_packets: "Timing packets",
};

const SEVERITY_COLORS: Record<string, string> = {
  Normal: "#22c55e",
  "Low Risk": "#3b82f6",
  "Medium Risk": "#ea580c",
  "High Risk": "#ef4444",
  Critical: "#7f1d1c",
};

const CODE_ICONS: Record<string, JSX.Element> = {
  battery: <BatteryLow className="text-slate-400" size={18} />,
  energy: <Zap className="text-slate-400" size={18} />,
  no_ack: <Signal className="text-slate-400" size={18} />,
  retrans: <Repeat className="text-slate-400" size={18} />,
  resets: <RefreshCcw className="text-slate-400" size={18} />,
  ok: <Cpu className="text-slate-400" size={18} />,
};

export default function Diagnostic() {
  const { id } = useParams();
  const { t, lang } = useLang();
  const [data, setData] = useState<TransponderDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setError("");
    setData(null);
    if (!id) return;
    api<TransponderDetail>(`/transponders/${id}`)
      .then((d) => setData(d))
      .catch((e) => setError(String(e.message || e)));
  }, [id]);

  if (error) {
    return (
      <div className="flex items-center justify-center h-64">
        <Link to="/monitoring">
          <Button variant="ghost">{t("back")}</Button>
        </Link>
      </div>
    );
  }
  if (!data) {
    return <div className="flex items-center justify-center h-64 text-slate-500">{t("loading")}</div>;
  }

  const d = data.device;
  const life = data.lifecycle;
  const sim = Array.isArray(data.similar) ? data.similar : [];
  const score = life.risk_score ?? 0;
  const sevColor = SEVERITY_COLORS[String(life.risk_level ?? "Normal")] ?? "#71717a";

  const factors = data.feature_contribution
    ? Object.entries(data.feature_contribution).map(([feature, weight]) => ({
        feature,
        weight,
      }))
    : [];

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/monitoring" className="surface p-2.5 text-slate-400 hover:border-white/10 hover:text-slate-200 transition-colors">
          <ArrowLeft size={17} />
        </Link>
        <div className="flex items-center gap-4">
          <div>
            <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
              Transpondeur <span className="id-mono text-cyan-300">{d.transponder_id}</span>
            </h1>
            <div className="mt-1 flex items-center gap-3 text-xs text-slate-500">
              <span>Segment <span className="text-slate-200">{d.segment_id}</span></span>
              <span className="id-mono">{d.segment_pos}</span>
              <span
                className={`inline-flex items-center gap-1.5 rounded-md border font-medium px-2 py-0.5 text-[10px]`}
                style={{ color: sevColor, borderColor: sevColor + "40", background: sevColor + "14" }}
              >
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: sevColor }} />
                {life.risk_level}
              </span>
            </div>
          </div>
          <button
            onClick={() => download(`/report/pdf?transponder=${d.transponder_id}`)}
            className="btn-ghost">
            <FileText size={15} /> PDF
          </button>
        </div>
      </header>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card>
          <SectionTitle>{t("technicalData")}</SectionTitle>
          <dl className="space-y-2.5 text-sm">
            {[
              [t("transponderId"), d.transponder_id],
              ["Segment", d.segment_id],
              [t("segmentPos"), d.segment_pos],
              [t("switchState"), d.switch_state],
              [t("regDate"), d.registration_date],
              [t("prodDate"), d.production_data],
              [t("revision"), d.product_revision],
              [t("batch"), d.sheet],
            ].map(([k, v]) => (
              <div key={k as string} className="flex justify-between gap-4 border-b border-white/10 pb-2">
                <dt className="text-slate-500">{k}</dt>
                <dd className="text-right text-slate-200">{v ?? "—"}</dd>
              </div>
            ))}
          </dl>
        </Card>

        <Card>
          <SectionTitle
            hint={`Médiane parc: ${data.fleet.battery_median.toFixed(3)} V / ${data.fleet.energy_median} mAh`}
          >
            {t("aiAnalysis")}
          </SectionTitle>
          <div className="mb-4 flex items-baseline gap-2">
            <span className="text-3xl font-bold tabular-nums text-slate-200">
              {score.toFixed(1)}
            </span>
            <span className="text-slate-500 text-sm">/ 100 {t("anomaly")}</span>
          </div>
          <div className="grid gap-2 mb-4">
            <StatisticalBadge
              label="Tension (V)"
              value={d.battery_voltage == null ? null : Number(d.battery_voltage)}
              threshold={data.thresholds?.battery_low ?? 3.356}
              kind="low"
            />
            <StatisticalBadge
              label="Resets"
              value={life.resets}
              threshold={data.thresholds?.resets_high ?? 16}
              kind="high"
            />
          </div>
          <ul className="space-y-2.5">
            {[
              ["Events", life.events],
              [t("noAck"), life.no_ack_events],
              [t("timing"), life.timing_packets?.toLocaleString()],
              [t("resets"), life.resets],
              [t("retrans"), life.retransmissions],
            ].map(([k, v]) => (
              <li key={k as string} className="flex justify-between border-b border-white/10 pb-1.5 text-sm">
                <span className="text-slate-500">{k}</span>
                <span className="tabular-nums text-slate-200">{v == null ? "—" : Number(v).toLocaleString()}</span>
              </li>
            ))}
          </ul>
          <p className="mt-4 text-[11px] leading-relaxed text-slate-500">{t("modelDisclaimer")}</p>
        </Card>

        <Card>
          <SectionTitle>{t("factors")}</SectionTitle>
          {factors.length === 0 ? (
            <p className="text-sm text-slate-500">—</p>
          ) : (
            <ul className="space-y-3">
              {factors.map((f) => {
                const weight = Number(f.weight) || 0;
                return (
                  <li key={f.feature}>
                    <div className="mb-1 flex justify-between text-xs">
                      <span className="text-slate-300">{FEATURE_LABELS[f.feature] || f.feature}</span>
                      <span className="tabular-nums text-slate-200">{weight}%</span>
                    </div>
                    <div className="h-1.5 w-full rounded-full bg-white/5">
                      <div className="h-full rounded-full bg-#3b82f6" style={{ width: `${Math.min(100, weight)}%` }} />
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
          <p className="mt-4 text-[11px] leading-relaxed text-slate-500">{t("modelDisclaimer")}</p>
        </Card>
      </div>

      <div className="space-y-3">
        {Array.isArray(data.diagnostics) ? data.diagnostics.map((diag, i) => (
          <div
            key={i}
            className="surface fade-in flex items-start gap-4 p-4 border-l-4"
            style={{
              borderLeftColor:
                diag.severity === "Critical" || diag.severity === "High Risk"
                  ? "#ef4444"
                  : diag.severity === "Medium Risk"
                  ? "#ea580c"
                  : "#22c55e",
            }}
          >
            <div className="mt-0.5">{CODE_ICONS[diag.code] || CODE_ICONS.ok}</div>
            <div className="flex-1">
              <div className="flex flex-wrap items-center gap-2 mb-1">
                <span className="font-semibold text-slate-100 text-xs uppercase tracking-[0.05em]">
                  {t("diagnostic")}
                </span>
                <span
                  className={`px-2 py-0.5 rounded-md text-[10px] font-bold ${
                    diag.severity === "Critical" || diag.severity === "High Risk"
                      ? "bg-red-900/20 border-red-900/50 text-red-400"
                      : diag.severity === "Medium Risk"
                      ? "bg-amber-900/20 border-amber-900/50 text-amber-400"
                      : "bg-#22c55e/20 border-#22c55e/50 text-#22c55e"
                  }`}
                >
                  {diag.severity}
                </span>
              </div>
              <div className="mb-2 text-sm text-slate-200 break-words">{split(diag.diagnostic, lang)}</div>
              <div className="text-[11px] text-slate-500 mb-2">{diag.statistical_justification}</div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold uppercase tracking-[0.05em] text-slate-500">
                  {t("solution")}
                </span>
                <span className="text-sm text-slate-300 break-words">{split(diag.solution, lang)}</span>
              </div>
            </div>
          </div>
        )) : (
          <div className="text-center py-4 text-sm text-slate-500">Aucun diagnostic disponible</div>
        )}
      </div>

      <Card>
        <SectionTitle hint="Médiane du parc (ligne rouge) vs transpondeurs du même segment">{t("similar")}</SectionTitle>
        <div className="grid gap-4 lg:grid-cols-3">
          <MiniBar title="mAh" data={sim.map((s) => ({ name: s.transponder_id, v: s.energy_mah }))} median={data.fleet.energy_median} />
          <MiniBar title="V" data={sim.map((s) => ({ name: s.transponder_id, v: s.battery_voltage }))} median={data.fleet.battery_median} decimals={3} />
          <MiniBar title={t("retrans")} data={sim.map((s) => ({ name: s.transponder_id, v: s.retransmissions }))} median={Math.max(...sim.map((s) => s.retransmissions), 1) * 0.6} decimals={0} />
        </div>
      </Card>
    </div>
  );
}

function MiniBar({ title, data, median, decimals = 0 }: { title: string; data: { name: string; v: number }[]; median: number; decimals?: number }) {
  return (
    <div>
      <div className="mb-1 text-xs font-semibold text-slate-400">{title}</div>
      <ResponsiveContainer width="100%" height={170}>
        <BarChart data={data}>
          <XAxis dataKey="name" tick={{ fill: "#71717a", fontSize: 9 }} angle={-40} textAnchor="end" height={44} interval={0} />
          <YAxis tick={{ fill: "#71717a", fontSize: 10 }} width={44} />
          <Tooltip />
          <ReferenceLine y={median} stroke="#ef4444" strokeDasharray="1 1" />
          <Bar dataKey="v" fill="#3b82f6" radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function scoreColor(s: number) {
  return s >= 70 ? "#ef4444" : s >= 55 ? "#f59e0c" : "#22c55e";
}

function split(text: string, lang: string) {
  const [fr, en] = text.split("|").map((s) => s.trim());
  return lang === "en" ? (en || fr) : (fr || en);
}
