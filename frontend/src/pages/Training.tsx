import { useEffect, useState } from "react";
import { Cpu, Play, BarChart3, Save, RefreshCcw, Sigma } from "lucide-react";
import { api, ModelInfo } from "../api";
import { useLang } from "../i18n";
import { Card, SectionTitle, Button, ErrorNote, Notify } from "../components/Ui";

interface EvalResult {
  method: string; folds: number; mean_anomaly_rate_per_fold: number;
  anomaly_rate_std: number; mean_decision_score: number; score_std: number; note: string;
}

export default function Training() {
  const { t } = useLang();
  const [info, setInfo] = useState<ModelInfo | null>(null);
  const [evalr, setEvalr] = useState<EvalResult | null>(null);
  const [contamination, setContamination] = useState(0.05);
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const refresh = () => { api<ModelInfo>("/model/info").then(setInfo).catch((e) => setError(String(e.message || e))); };
  useEffect(refresh, []);

  const run = (what: "train" | "evaluate") => async () => {
    setBusy(what); setError(""); setMsg("");
    try {
      if (what === "train") {
        const r = await api<ModelInfo>("/model/train", { method: "POST", body: JSON.stringify({ contamination }) });
        setMsg(`Modèle entraîné — ${r.n_train} lignes, contamination ${r.contamination} · taux d'anomalies ${(r.stability.holdout_anomaly_rate * 100).toFixed(1)}%`);
      } else {
        const r = await api<EvalResult>("/model/evaluate", { method: "POST", body: "{}" });
        setEvalr(r);
      }
      refresh();
    } catch (e) { setError(String((e as Error).message || e)); }
    setBusy("");
  };

  if (error && !info) return <ErrorNote message={error} />;
  if (!info) return <div className="flex items-center justify-center h-64 text-slate-500">{t("loading")}</div>;

  const ready = info.status === "ready";

  return (
    <div className="space-y-5 max-w-5xl">
      <header>
        <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
          <Cpu className="text-cyan-400" size={20} /> {t("training")}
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
          <div className={`text-lg font-semibold flex items-center gap-2 ${ready ? "text-#22c55e" : "text-#f59e0c"}`}>
            {ready ? "● Ready" : "○ Not trained"}
          </div>
          <div className="stat-label">{t("modelStatus")}</div>
          {ready && <div className="mt-1 text-[11px] text-slate-500">{t("lastTrain")}: {info.trained_at?.replace("T", " ")}</div>}
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <SectionTitle hint="IsolationForest · StandardScaler">Pipeline</SectionTitle>
          <div className="space-y-3 text-sm">
            <div className="flex items-center justify-between gap-4">
              <span className="text-slate-500">Modèle sélectionné</span>
              <span className="id-mono text-slate-200">IsolationForest(n=200)</span>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-slate-500 whitespace-nowrap">{t("contamination")}</span>
              <input type="number" step="0.01" min="0.01" max="0.4" value={contamination}
                onChange={(e) => setContamination(Number(e.target.value))}
                className="input w-28" />
            </div>
            <div className="text-xs text-slate-500">
              {t("modelParams")}: {Object.entries({ n_estimators: 200, contamination: info.contamination, standardScaler: true, features: info.features?.length || 7 })
                .map(([k, v]) => `${k}=${v}`).join(", ")}
            </div>
            <div className="flex flex-wrap gap-2 pt-2">
              <Button onClick={run("train")} disabled={!!busy}>
                {busy === "train" ? <RefreshCcw size={15} /> : <Play size={15} />} {t("trainModel")}
              </Button>
              <Button variant="ghost" onClick={run("evaluate")} disabled={!!busy}>
                {busy === "evaluate" ? <RefreshCcw size={15} /> : <BarChart3 size={15} />} {t("evaluate")}
              </Button>
              <Button variant="ghost" disabled={!ready} onClick={() => setMsg("Le modèle est sauvegardé automatiquement (joblib) après chaque entraînement.")}>
                <Save size={15} /> {t("saveModel")}
              </Button>
              <Button variant="ghost" onClick={run("train")} disabled={!!busy}>
                <Sigma size={15} /> {t("retrain")}
              </Button>
            </div>
          </div>
          {msg && <div className="mt-3"><Notify message={msg} kind="success" /></div>}
          {error && <div className="mt-3"><ErrorNote message={error} /></div>}
        </Card>

        <Card>
          <SectionTitle hint={ready ? info.features?.map((f) => f.replace("_", " ")).join(" · ") : ""}>
            {t("evaluation")}
          </SectionTitle>
          {evalr ? (
            <div className="space-y-2.5 text-sm">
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
          ) : (
            <p className="text-sm text-slate-500">Cliquez sur « {t("evaluate")} ». {t("modelDisclaimer")}</p>
          )}
        </Card>
      </div>
    </div>
  );
}
