import { useEffect, useState } from "react";
import { Upload, FileSpreadsheet, CheckCircle2 } from "lucide-react";
import { api, Transponder, RISK_COLORS, Risk, download } from "../api";
import { useLang } from "../i18n";
import { Card, SectionTitle, Button, RiskBadge, ErrorNote, Notify } from "../components/Ui";

interface ImportResult {
  analysis_id: string;
  stats: { total_rows: number; invalid_rows: number; invalid_cells: number; deduplicated: number; sheets: number; rows_after_dedup: number };
  preview: Transponder[];
  risk_distribution: Record<string, number>;
}

interface Analysis { id: string; name: string; source: string; created_at: string; stats?: ImportResult["stats"]; has_data: boolean; active: boolean }

export default function ImportPage() {
  const { t } = useLang();
  const [result, setResult] = useState<ImportResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [history, setHistory] = useState<Analysis[]>([]);

  const refresh = () => { api<Analysis[]>("/analyses").then(setHistory).catch(() => {}); };
  useEffect(refresh, []);

  const upload = async (file: File) => {
    setBusy(true); setError("");
    const form = new FormData();
    form.append("file", file);
    try {
      setResult(null);
      const r = await api<ImportResult>("/import", { method: "POST", body: form, headers: {} as HeadersInit });
      setResult(r);
      refresh();
    } catch (e) { setError(String((e as Error).message || e)); }
    setBusy(false);
  };

  const activate = async (id: string) => {
    try { await api(`/analyses/${id}/activate`, { method: "POST", body: "" }); refresh(); }
    catch (e) { setError(String((e as Error).message || e)); }
  };

  return (
    <div className="space-y-5 max-w-5xl">
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
          <Upload className="text-cyan-400" size={20} /> {t("import")}
        </h1>
        <div className="flex gap-2">
          <Button variant="ghost" onClick={() => download("/export?fmt=xlsx")}><FileSpreadsheet size={15} /> {t("exportXlsx")}</Button>
          <Button variant="ghost" onClick={() => download("/report/pdf")}><FileSpreadsheet size={15} /> {t("downloadPdf")}</Button>
        </div>
      </header>

      <label className="surface cursor-pointer flex flex-col items-center justify-center gap-3 p-6 text-center transition hover:border-white/10">
        <input type="file" accept=".xlsx,.xls" className="hidden"
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
        <FileSpreadsheet size={40} className="text-cyan-400" />
        <div className="font-semibold text-slate-200">{busy ? "Analyse en cours…" : t("importXlsx")}</div>
        <div className="text-xs text-slate-500">Lecture → vérification de la structure → nettoyage → analyse IA · export Excel/CSV dispo en haut à droite</div>
        {busy && <div className="h-1 w-52 rounded-full bg-white/5 overflow-hidden"><div className="h-full bg-slate-400" /></div>}
      </label>
      {error && <ErrorNote message={error} />}

      {result && (
        <>
          <div className="grid gap-4 lg:grid-cols-5">
            {[
              ["Feuilles", result.stats.sheets], ["Lignes", result.stats.rows_after_dedup],
              ["Doublons supprimés", result.stats.deduplicated], ["Lignes invalides", result.stats.invalid_rows],
              ["Cellules invalides", result.stats.invalid_cells],
            ].map(([k, v]) => (
              <Card key={k as string} className="p-4">
                <div className="text-2xl font-semibold tabular-nums">{Number(v)}</div>
                <div className="stat-label">{k}</div>
              </Card>
            ))}
          </div>
          <Notify message={`Analyse IA exécutée (${Object.values(result.risk_distribution).reduce((a, b) => a + b, 0)} transpondeurs) — devient le jeu de données actif du tableau de bord.`} kind="success" />
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <SectionTitle>Distribution du risque</SectionTitle>
              {Object.entries(result.risk_distribution).map(([level, count]) => (
                <div key={level} className="mb-2">
                  <div className="mb-1 flex justify-between text-xs">
                    <span className="flex items-center gap-2"><span className="h-2 w-2 rounded-full" style={{ background: RISK_COLORS[level as Risk] }} />{level}</span>
                    <span className="tabular-nums text-slate-400">{count}</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-white/5">
                    <div className="h-1.5 rounded-full" style={{ width: `${count * 3}%` , background: RISK_COLORS[level as Risk] }} />
                  </div>
                </div>
              ))}
            </Card>
            <Card className="!p-0 overflow-hidden">
              <div className="px-4 pt-4"><SectionTitle>{t("preview")}</SectionTitle></div>
              <table className="w-full text-sm">
                <thead><tr className="bg-white/5 text-[10px] uppercase text-slate-400">
                  <th className="px-3 py-2 text-left">ID</th><th className="px-3 py-2">V</th>
                  <th className="px-3 py-2">mAh</th><th className="px-3 py-2">Score</th><th className="px-3 py-2">Risk</th>
                </tr></thead>
                <tbody>
                  {result.preview.slice(0, 10).map((p) => (
                    <tr key={p.transponder_id} className="border-b border-white/5">
                      <td className="px-3 py-1.5 id-mono text-slate-300 text-left">{p.transponder_id}</td>
                      <td className="px-3 py-1.5 text-center mono">{p.battery_voltage?.toFixed(2)}</td>
                      <td className="px-3 py-1.5 text-center mono">{p.energy_mah}</td>
                      <td className="px-3 py-1.5 text-center mono">{p.anomaly_score?.toFixed(1)}</td>
                      <td className="px-3 py-1.5 text-center"><RiskBadge level={p.risk_level} small /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          </div>
        </>
      )}

      <Card>
        <SectionTitle>{t("analysisHistory")}</SectionTitle>
        <div className="space-y-2">
          {history.map((a) => (
            <div key={a.id} className="surface flex items-center gap-3 px-4 py-2.5 text-sm">
              <CheckCircle2 size={16} className={a.has_data ? "text-#22c55e" : "text-slate-600"} />
              <div className="flex-1">
                <div className="font-medium text-slate-200">{a.name}</div>
                <div className="text-[11px] text-slate-500">
                  {a.id === "base" ? "jeu de référence · ACT.xlsx" : `${a.created_at} · ${a.stats?.rows_after_dedup ?? "?"} lignes`} · {a.stats?.invalid_rows ?? "—"} invalides
                </div>
              </div>
              {a.active ? (
                <span className="rounded-md bg-#22c55e/20 px-3 py-1 text-[11px] font-semibold text-#22c55e border border-#22c55e/40">{t("active")}</span>
              ) : (
                <button onClick={() => activate(a.id)} className="rounded-md border border-white/10 px-3 py-1 text-xs text-slate-300 hover:border-white/20 hover:text-slate-200">{t("activate")}</button>
              )}
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
