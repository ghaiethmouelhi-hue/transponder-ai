import { useEffect, useState } from "react";
import { SlidersHorizontal, Save } from "lucide-react";
import { api } from "../api";
import { useLang } from "../i18n";
import { Card, SectionTitle, Button, ErrorNote, Notify } from "../components/Ui";

const FIELDS: [string, string, number][] = [
  ["battery_low", "potentiometer", 0.01],
  ["energy_high_ratio", "ratio", 0.1],
  ["no_ack_ratio_high", "ratio", 0.05],
  ["retrans_high_ratio", "ratio", 0.1],
  ["resets_high", "count", 1],
];

export default function Settings() {
  const { t } = useLang();
  const [cfg, setCfg] = useState<Record<string, number> | null>(null);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api<Record<string, number>>("/config").then(setCfg).catch((e) => setError(String(e.message || e)));
  }, []);

  if (!cfg) return <div className="flex items-center justify-center h-64 text-slate-500">{t("loading")}</div>;

  const save = async () => {
    setError("");
    try {
      const r = await api<{ message: string; thresholds: Record<string, number> }>("/config", {
        method: "POST", body: JSON.stringify({ thresholds: cfg }),
      });
      setMsg(r.message + " — les seuils sont appliqués aux diagnostics et aux tableaux.");
      setCfg(r.thresholds);
    } catch (e) { setError(String((e as Error).message || e)); }
  };

  const num = (k: string, v: number) => setCfg({ ...cfg, [k]: v });

  return (
    <div className="space-y-5 max-w-3xl">
      <header>
        <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
          <SlidersHorizontal className="text-cyan-400" size={20} /> {t("settings")}
        </h1>
        <p className="mt-1 text-sm text-slate-500">Les seuils pilotent les diagnostics par règles et les niveaux de risque. Basés sur le parc réel (médiane 3,496 V etc.).</p>
      </header>

      <Card>
        <SectionTitle>{t("thresholds")}</SectionTitle>
        <div className="space-y-3">
          {[...FIELDS, ...(["risk_medium", "risk_high", "risk_critical"] as const).map((k) => [k, "score", 5] as [string, string, number])].map(([k, kind, step]) => (
            <div key={k} className="flex items-center justify-between gap-4 border-b border-white/10 pb-3">
              <label className="text-sm text-slate-300">{t(k) || k}</label>
              <input type="number" step={step} value={cfg[k]} onChange={(e) => num(k, Number(e.target.value))}
                className="input w-28" />
            </div>
          ))}
        </div>
        <div className="mt-4">
          <Button onClick={save}><Save size={15} /> {t("save")}</Button>
        </div>
        {msg && <div className="mt-3"><Notify message={msg} kind="success" /></div>}
        {error && <div className="mt-3"><ErrorNote message={error} /></div>}
      </Card>

      <Card>
        <SectionTitle>Intégrations futures</SectionTitle>
        <ul className="space-y-2 text-sm text-slate-400">
          {["PLC", "MES", "SCADA", "Base de données industrielle"].map((s) => (
            <li key={s} className="flex items-center justify-between border-b border-white/10 pb-2">
              <span>{s}</span>
              <span className="rounded-md border border-amber-900/40 bg-amber-900/10 px-2.5 py-0.5 text-[11px] font-semibold text-amber-400">Non connecté — prévu pour une intégration future</span>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
