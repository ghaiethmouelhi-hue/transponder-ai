import { useEffect, useState } from "react";
import { Wrench, FileText } from "lucide-react";
import { api, Risk, download } from "../api";
import { useLang } from "../i18n";
import { Card, SectionTitle, RiskBadge, ErrorNote } from "../components/Ui";

interface Reco {
  transponder_id: string; segment_id: string; segment_pos: string;
  battery_voltage: number; energy_mah: number; anomaly_score: number; risk_level: Risk;
  priority: number; anomaly_types: string[]; diagnostic: string; solution: string;
}

const TYPE_LABELS: Record<string, string> = {
  battery: "Batterie", energy: "Énergie", no_ack: "Communication",
  retrans: "Transmission", resets: "Instabilité", ok: "OK",
};

export default function Recommendations() {
  const { t, lang } = useLang();
  const [items, setItems] = useState<Reco[]>([]);
  const [risk, setRisk] = useState("all");
  const [error, setError] = useState("");

  useEffect(() => {
    const p = new URLSearchParams({ risk, limit: "120" });
    api<{ items: Reco[] }>(`/recommendations?${p}`)
      .then((d) => setItems(d.items))
      .catch((e) => setError(String(e.message || e)));
  }, [risk]);

  if (error) return <ErrorNote message={error} />;

  return (
    <div className="space-y-5 max-w-5xl">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
          <Wrench className="text-cyan-400" size={20} /> {t("recommendations")}
        </h1>
        <div className="flex items-center gap-2">
          <select value={risk} onChange={(e) => setRisk(e.target.value)}
            className="input w-48">
            <option value="all">{t("allRisks")}</option>
            <option value="Critical">Critical</option>
            <option value="High Risk">High Risk</option>
            <option value="Medium Risk">Medium Risk</option>
            <option value="Low Risk">Low Risk</option>
          </select>
          <button onClick={() => download("/report/pdf")}
            className="btn-ghost">
            <FileText size={15} /> {t("downloadPdf")}
          </button>
        </div>
      </header>

      <Card className="!p-0 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-white/10 bg-white/5 text-[10px] uppercase tracking-[0.04em] text-slate-500">
              <th className="px-4 py-3 text-left">{t("priority")}</th>
              <th className="px-3 py-3 text-left">ID</th>
              <th className="px-3 py-3 text-left">Segment</th>
              <th className="px-3 py-3 text-left">{t("anomalyType")}</th>
              <th className="px-3 py-3">{t("risk")}</th>
              <th className="px-3 py-3 text-left">{t("diagnostic")}</th>
              <th className="px-3 py-3 text-left">{t("solution")}</th>
            </tr>
          </thead>
          <tbody>
            {items.map((r) => (
              <tr key={r.transponder_id} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                <td className="px-4 py-3">
                  <span className={`inline-flex h-6 w-6 items-center justify-center rounded-md text-xs font-bold ${
                    r.priority === 1 ? "bg-red-900/20 text-red-400 border border-red-900/50" :
                    r.priority === 2 ? "bg-amber-900/20 text-amber-400 border border-amber-900/50" :
                    "bg-white/5 text-slate-400 border border-white/10"
                  }`}>
                    {r.priority}
                  </span>
                </td>
                <td className="px-3 py-3 id-mono text-cyan-300">{r.transponder_id}</td>
                <td className="px-3 py-3 text-slate-300"><div>{r.segment_id}</div><div className="id-mono text-[10px] text-slate-500">{r.segment_pos}</div></td>
                <td className="px-3 py-3">
                  <div className="flex flex-wrap gap-1">
                    {r.anomaly_types.map((x) => (
                      <span key={x} className="rounded-md border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] text-slate-300">{TYPE_LABELS[x] || x}</span>
                    ))}
                  </div>
                </td>
                <td className="px-3 py-3"><RiskBadge level={r.risk_level} small /></td>
                <td className="px-3 py-3 text-slate-200 text-sm">{split(r.diagnostic, lang)}</td>
                <td className="px-3 py-3 text-slate-400 text-sm leading-snug">{split(r.solution, lang)}</td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan={7} className="px-4 py-10 text-center text-slate-500">{t("none")}</td></tr>}
          </tbody>
        </table>
      </Card>
    </div>
  );
}

function split(text: string, lang: string) {
  const [fr, en] = text.split("|").map((s) => s.trim());
  return lang === "en" ? (en || fr) : (fr || en);
}
