import { useState, useEffect, useRef } from "react";
import { Cpu, Play, BarChart3, Save, RefreshCcw, Sigma, Activity, Share2, Layers } from "lucide-react";
import { api, ModelInfo, download } from "../api";
import { useLang } from "../i18n";
import { Card, SectionTitle, Button, ErrorNote, Notify, ProgressRing, PlayButton, EmptyState } from "../components/Ui";

interface EvalResult {
  method: string; folds: number; mean_anomaly_rate_per_fold: number;
  anomaly_rate_std: number; mean_decision_score: number; score_std: number; note: string;
}

export default function AI() {
  const { t, lang } = useLang();
  const [info, setInfo] = useState<ModelInfo | null>(null);
  const [evalr, setEvalr] = useState<EvalResult | null>(null);
  const [contamination, setContamination] = useState(0.05);
  const [analyzing, setAnalyzing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const intervalRef = useRef<number | null>(null);

  const refresh = () => api<ModelInfo>("/model/info").then(setInfo).catch((e) => setError(String(e.message || e)));
  useEffect(() => { void refresh(); }, []);

  const runTrain = async () => {
    setAnalyzing(true); setError(""); setMsg(""); setProgress(0);
    const start = Date.now();
    try {
      const id = setInterval(() => {
        const elapsed = Math.min((Date.now() - start) / 3000, 0.9);
        setProgress(Math.round(elapsed * 100));
      }, 150);
      intervalRef.current = id;

      const r = await api<ModelInfo>("/model/train", { method: "POST", body: JSON.stringify({ contamination }) });
      clearInterval(intervalRef.current!);
      setProgress(100);
      setMsg(`Modèle entraîné — ${r.n_train} lignes, contamination ${r.contamination} · taux d'anomalies ${(r.stability.holdout_anomaly_rate * 100).toFixed(1)} %`);
      setTimeout(() => setAnalyzing(false), 400);
      refresh();
    } catch (e) {
      clearInterval(intervalRef.current!);
      setAnalyzing(false);
      setError(String((e as Error).message || e));
    }
  };

  const runEval = async () => {
    setAnalyzing(true); setError(""); setProgress(0);
    const start = Date.now();
    try {
      const id = setInterval(() => setProgress(Math.min((Date.now() - start) / 1500 * 100, 90)), 150);
      const r = await api<EvalResult>("/model/evaluate", { method: "POST", body: "{}" });
      clearInterval(intervalRef.current!);
      setProgress(100);
      setEvalr(r);
      setTimeout(() => setAnalyzing(false), 300);
    } catch (e) { setAnalyzing(false); setError(String((e as Error).message || e)); }
  };

  if (!info) return <div className="flex items-center justify-center h-64 text-slate-500">{t("loading")}</div>;

  const ready = info.status === "ready";

  return (
    <div className="space-y-5 max-w-5xl">
      <header>
        <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
          <Cpu className="text-cyan-400" size={20} /> {t("ai_center")}
        </h1>
        <p className="mt-1 text-sm text-slate-500">{t("modelDisclaimer")}</p>
      </header>

      <div className="grid gap-4 lg:grid-cols-4">
        <Card className="flex flex-col items-center justify-center h-24 p-4 surface shadow-sm">
          <div className="text-2xl font-semibold tabular-nums">{info.n_train?.toLocaleString() ?? "—"}</div>
          <div className="stat-label">{t("rowsUsed")}</div>
        </Card>
        <Card className="flex flex-col items-center justify-center h-24 p-4 surface shadow-sm">
          <div className="text-2xl font-semibold tabular-nums">{info.n_excluded ?? "—"}</div>
          <div className="stat-label">{t("rowsExcluded")}</div>
        </Card>
        <Card className="flex flex-col items-center justify-center h-24 p-4 surface shadow-sm">
          <div className="text-2xl font-semibold tabular-nums">{info.n_features ?? "—"}</div>
          <div className="stat-label">{t("features")}</div>
        </Card>
        <Card className="flex flex-col items-center justify-center h-24 p-4 surface shadow-sm">
          <ProgressRing pct={ready ? 100 : 0} label={t("modelStatus")} />
          <div className="mt-2 text-[11px] text-slate-500">{ready ? info.trained_at?.replace("T", " ") : "—"}</div>
        </Card>
      </div>

      <Card>
        <SectionTitle>{t("training")}</SectionTitle>
        <div className="space-y-4">
          <div className="flex items-center justify-between gap-4">
            <span className="text-sm text-slate-500">{t("contamination")}</span>
            <div className="flex items-center gap-3 w-64">
              <input type="range" min="0.01" max="0.4" step="0.01" value={contamination}
                onChange={(e) => setContamination(Number(e.target.value))}
                className="w-full h-2 bg-white/5 rounded-lg appearance-none cursor-pointer accent-#ef4444" />
              <span className="text-sm id-mono text-slate-200 w-10 text-right">{contamination}</span>
            </div>
          </div>
          <div className="grid gap-3 lg:grid-cols-3">
            <PlayButton onClick={runTrain} disabled={analyzing}>
              {analyzing ? <RefreshCcw size={15} /> : <Play size={15} />}
              {analyzing ? t("analyseRunning") : t("trainModel")}
            </PlayButton>
            <Button variant="ghost" onClick={runEval} disabled={analyzing}>
              {analyzing ? <RefreshCcw size={15} /> : <BarChart3 size={15} />}
              {t("evaluate")}
            </Button>
            <Button variant="ghost" disabled={!ready || analyzing}
              onClick={() => setMsg("Le modèle est sauvegardé automatiquement (joblib) après chaque entraînement.")}>
              <Save size={15} /> {t("saveModel")}
            </Button>
          </div>
          {analyzing && (
            <div className="mt-4 flex items-center gap-4">
              <ProgressRing pct={progress} label="Entraînement" />
              <div className="flex-1">
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-500">Progression</span>
                  <span className="tabular-nums text-slate-200">{progress}%</span>
                </div>
                <div className="h-2 w-full rounded-full bg-white/5 overflow-hidden">
                  <div className="h-full bg-#3b82f6" style={{ width: `${progress}%` }} />
                </div>
              </div>
            </div>
          )}
          {msg && <div className="mt-3"><Notify message={msg} kind="success" /></div>}
          {error && <div className="mt-3"><ErrorNote message={error} /></div>}
        </div>
      </Card>

      <Card>
        <SectionTitle>{t("evaluation")}</SectionTitle>
        {evalr ? (
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="space-y-3 text-sm">
              {[["Stabilité K-Fold", `${evalr.folds} folds`],
                ["Taux anomalie / fold", `${(evalr.mean_anomaly_rate_per_fold * 100).toFixed(2)} %`],
                ["Écart-type inter-folds", evalr.anomaly_rate_std.toFixed(4)],
                ["Score décision moyen", evalr.mean_decision_score.toFixed(4)]].map(([k, v]) => (
                <div key={k} className="flex justify-between border-b border-white/10 pb-2">
                  <span className="text-slate-500">{k}</span><span className="tabular-nums text-slate-200">{v}</span>
                </div>
              ))}
              <p className="pt-2 text-[11px] leading-relaxed text-slate-500">{evalr.note}</p>
            </div>
            <Card className="surface p-4 border border-white/10">
              <div className="text-[10px] font-semibold uppercase tracking-[0.05em] text-slate-500 mb-2">Ce que signifie l'évaluation</div>
              <div className="text-xs text-slate-300 leading-relaxed">
                Aucun label de panne n'existe dans les données. Cette évaluation mesure la <strong>stabilité</strong>
                du score d'anomalie entre les plis (K-Fold), <strong>pas</strong> l'exactitude sur des pannes réelles.
              </div>
            </Card>
          </div>
        ) : (
          <PlayButton onClick={runEval} disabled={analyzing}>
            <BarChart3 size={15} /> {t("evaluate")}
          </PlayButton>
        )}
      </Card>

      <Card>
        <SectionTitle>{t("compareTitle")}</SectionTitle>
        <p className="text-sm text-slate-500 mb-4">{t("compareHint")}</p>
        <div className="flex gap-2 mb-4">
          <input id="cmpId" className="flex-1 input" placeholder="ID transpondeur…" />
          <Button onClick={() => {}}>Ajouter</Button>
        </div>
        <EmptyState title="Comparaison de transpondeurs" hint="Sélectionnez des transpondeurs depuis le tableau de surveillance pour les comparer ici." icon={<Activity size={24} />} />
      </Card>

      <Card>
        <SectionTitle>{t("resetCauses")}</SectionTitle>
        <div className="surface p-4 border border-white/10">
          <div className="text-xs text-slate-300 leading-relaxed">{t("resetCausesText")}</div>
        </div>
      </Card>
    </div>
  );
}
