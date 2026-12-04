import { useEffect, useState } from "react";
import { Sigma, Play, Gauge, Wrench, Layers, AlertTriangle } from "lucide-react";
import {
  getOptimizeConstraints, optimizeSchedule,
  OptConstraints, OptParams, OptResult,
} from "../api";
import { Card, StatCard, SectionTitle, RiskBadge, ErrorNote, Skeleton, Button } from "../components/Ui";
import { useLang } from "../i18n";

const EMPTY: OptParams = {
  horizon_days: 5, technicians: 2, hours_per_day_per_tech: 8,
  budget: 2500, max_candidates: 30,
};

export default function Optimization() {
  const { lang } = useLang();
  const fr = lang !== "en";
  const L = (a: string, b: string) => (fr ? a : b);

  const [form, setForm] = useState<OptParams>(EMPTY);
  const [cons, setCons] = useState<OptConstraints | null>(null);
  const [res, setRes] = useState<OptResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getOptimizeConstraints()
      .then((c) => { setCons(c); setForm(c.defaults); })
      .catch((e) => setError(String(e.message || e)));
  }, []);

  const run = async () => {
    setLoading(true); setError("");
    try {
      setRes(await optimizeSchedule(form));
    } catch (e: any) {
      setError(String(e.message || e));
    } finally {
      setLoading(false);
    }
  };

  const set = (k: keyof OptParams, v: string) =>
    setForm((f) => ({ ...f, [k]: Number(v) }));

  const cap = form.technicians * form.hours_per_day_per_tech;

  return (
    <div className="space-y-5 max-w-6xl">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Sigma className="text-cyan-400" size={20} />
            {L("Optimisation des interventions", "Maintenance Optimization")}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            {L("Ordonnancement sous contraintes (PLNE) — sélection, budget et capacité",
               "Constraint scheduling (MILP) — selection, budget and capacity")}
          </p>
        </div>
        {res && (
          <span className={`text-xs px-2 py-1 rounded-md border ${res.solver.status === "Optimal"
            ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
            : "border-amber-500/30 bg-amber-500/10 text-amber-300"}`}>
            CBC · {res.solver.status}
          </span>
        )}
      </header>

      {error && <ErrorNote message={error} />}

      <Card>
        <SectionTitle hint={cons ? `${cons.available.candidates} ${L("candidats disponibles", "candidates available")}` : undefined}>
          {L("Paramètres du plan", "Plan parameters")}
        </SectionTitle>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <Field label={L("Horizon (jours)", "Horizon (days)")} value={form.horizon_days} onChange={(v) => set("horizon_days", v)} min={1} max={30} />
          <Field label={L("Techniciens", "Technicians")} value={form.technicians} onChange={(v) => set("technicians", v)} min={1} max={50} />
          <Field label={L("Heures/jour/tech", "Hours/day/tech")} value={form.hours_per_day_per_tech} onChange={(v) => set("hours_per_day_per_tech", v)} min={1} max={24} step={0.5} />
          <Field label={L("Budget (EUR)", "Budget (EUR)")} value={form.budget} onChange={(v) => set("budget", v)} min={0} step={100} />
          <Field label={L("Candidats max", "Max candidates")} value={form.max_candidates} onChange={(v) => set("max_candidates", v)} min={1} max={200} />
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <Button onClick={run} loading={loading}>
            <Play size={15} /> {L("Générer le planning", "Generate plan")}
          </Button>
          <span className="text-xs text-slate-500">
            {L("Capacité", "Capacity")} : {form.technicians} × {form.hours_per_day_per_tech}h = {cap}h/{L("jour", "day")}
          </span>
        </div>
      </Card>

      {loading && <Card><Skeleton h="8rem" /></Card>}

      {res && (
        <>
          <Card>
            <SectionTitle hint={`${L("objectif", "objective")} ${res.solver.objective} · ${res.solver.variables} ${L("variables", "variables")} · ${res.solver.constraints} ${L("contraintes", "constraints")}`}>
              {L("Gain de l'optimisation exacte", "Gain from exact optimization")}
            </SectionTitle>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <Metric label={L("Interventions planifiées", "Scheduled interventions")} good={res.kpis.selected} base={res.baseline.selected} />
              <Metric label={L("Couverture priorité", "Priority coverage")} good={res.kpis.priority_covered_pct} base={res.baseline.priority_covered_pct} suffix="%" />
              <Metric label={L("Heures mobilisées", "Hours used")} good={res.kpis.total_hours} base={res.baseline.total_hours} suffix="h" />
              <Metric label={L("Coût", "Cost")} good={res.kpis.total_cost} base={res.baseline.total_cost} lowerIsBetter />
            </div>
          </Card>

          <div className="grid md:grid-cols-3 gap-3">
            <StatCard label={L("Solution optimale", "Optimal solution")} accent="cyan" icon={Wrench}
              value={`${res.kpis.selected}/${res.kpis.candidates}`} sub={L("appareils retenus", "devices selected")} />
            <StatCard label={L("Utilisation capacité", "Capacity utilization")} accent="green" icon={Gauge}
              value={`${res.kpis.hours_util_pct}%`} sub={`${res.kpis.total_hours}/${res.kpis.capacity_hours} h`} />
            <StatCard label={L("Budget consommé", "Budget used")} accent="amber" icon={Layers}
              value={`${res.kpis.budget_util_pct}%`} sub={`${res.kpis.total_cost}/${res.kpis.budget} EUR`} />
          </div>

          <Card>
            <SectionTitle>{L("Charge par jour", "Daily workload")}</SectionTitle>
            <div className="space-y-2">
              {res.per_day.map((d) => (
                <div key={d.day} className="flex items-center gap-3">
                  <span className="w-24 text-xs text-slate-400">{L("Jour", "Day")} {d.day}</span>
                  <div className="h-2 flex-1 rounded-full bg-white/5 overflow-hidden">
                    <div className="h-full rounded-full bg-cyan-500/70" style={{ width: `${Math.min(100, d.utilization_pct)}%` }} />
                  </div>
                  <span className="w-44 text-right text-xs text-slate-500">
                    {d.devices} {L("appareils", "devices")} · {d.hours}/{d.capacity_hours} h
                  </span>
                </div>
              ))}
            </div>
          </Card>

          <Card className="!p-0 overflow-hidden">
            <div className="px-4 pt-4 pb-2">
              <SectionTitle>{L("Planning d'intervention", "Intervention schedule")}</SectionTitle>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-white/10 bg-white/5 text-[10px] uppercase tracking-[0.04em] text-slate-500">
                    <th className="px-4 py-3 text-left">{L("Jour", "Day")}</th>
                    <th className="px-3 py-3 text-left">ID</th>
                    <th className="px-3 py-3 text-left">Segment</th>
                    <th className="px-3 py-3 text-left">{L("Risque", "Risk")}</th>
                    <th className="px-3 py-3 text-right">Score</th>
                    <th className="px-3 py-3 text-right">{L("Durée", "Duration")}</th>
                    <th className="px-3 py-3 text-right">Coût</th>
                    <th className="px-3 py-3 text-left">{L("Diagnostic", "Diagnostic")}</th>
                  </tr>
                </thead>
                <tbody>
                  {res.schedule.map((it) => (
                    <tr key={`${it.transponder_id}-${it.day}`} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                      <td className="px-4 py-3 text-xs text-slate-400 whitespace-nowrap">J{it.day} · {it.date}</td>
                      <td className="px-3 py-3 id-mono text-cyan-300">{it.transponder_id}</td>
                      <td className="px-3 py-3 text-slate-300">
                        <div>{it.segment_id}</div>
                        <div className="id-mono text-[10px] text-slate-500">{it.segment_pos}</div>
                      </td>
                      <td className="px-3 py-3"><RiskBadge level={it.risk_level} small /></td>
                      <td className="px-3 py-3 text-right text-slate-300">{it.risk_score.toFixed(1)}</td>
                      <td className="px-3 py-3 text-right text-slate-400">{it.duration_h} h</td>
                      <td className="px-3 py-3 text-right text-slate-400">{it.cost} EUR</td>
                      <td className="px-3 py-3 text-slate-400 text-xs leading-snug max-w-[22rem]">{it.diagnostic}</td>
                    </tr>
                  ))}
                  {res.schedule.length === 0 && (
                    <tr>
                      <td colSpan={8} className="px-4 py-10 text-center text-slate-500">
                        {L("Aucune intervention sélectionnée avec ces contraintes.", "No intervention selected with these constraints.")}
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>

          <Card>
            <SectionTitle hint="PuLP / CBC">{L("Modèle de recherche opérationnelle", "Operations research model")}</SectionTitle>
            <div className="grid md:grid-cols-2 gap-4 text-sm text-slate-400">
              <div className="space-y-1.5">
                <p><span className="text-slate-200 font-medium">{L("Décision", "Decision")} :</span> {L("quels appareils réparer et quel jour.", "which devices to repair and on which day.")}</p>
                <p><span className="text-slate-200 font-medium">{L("Variables", "Variables")} :</span> x[i,t] ∈ {"{0,1}"} {L("(appareil i planifié le jour t)", "(device i scheduled on day t)")}, y[i] ∈ {"{0,1}"} {L("(sélectionné)", "(selected)")}.</p>
                <p><span className="text-slate-200 font-medium">{L("Objectif", "Objective")} :</span> max Σ priorité[i]·y[i] − ε·Σ t·x[i,t].</p>
              </div>
              <div className="space-y-1.5">
                <p><span className="text-slate-200 font-medium">{L("Contraintes", "Constraints")} :</span></p>
                <ul className="list-disc pl-5 space-y-1">
                  <li>{L("une intervention par appareil sélectionné ;", "one intervention per selected device;")}</li>
                  <li>{L("échéances dures selon le niveau de risque ;", "hard deadlines by risk level;")}</li>
                  <li>{L("heures disponibles par jour = techniciens × heures ;", "daily hours = technicians × hours;")}</li>
                  <li>{L("budget total de pièces détachées.", "total spare-parts budget.")}</li>
                </ul>
                <p className="flex items-center gap-1.5 text-xs text-slate-500">
                  <AlertTriangle size={12} />
                  {L("Comparé à une heuristique gloutonne pour mesurer l'apport de l'optimisation exacte.",
                     "Compared with a greedy heuristic to quantify the value of exact optimization.")}
                </p>
              </div>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}

function Field({ label, value, onChange, min, max, step }: {
  label: string; value: number; onChange: (v: string) => void;
  min?: number; max?: number; step?: number;
}) {
  return (
    <label className="block text-xs text-slate-400">
      {label}
      <input
        type="number" value={value} min={min} max={max} step={step}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded-lg border border-white/10 bg-black/30 px-3 py-2 text-sm text-slate-200 outline-none focus:border-cyan-400/50"
      />
    </label>
  );
}

function Metric({ label, good, base, suffix = "", lowerIsBetter = false }: {
  label: string; good: number; base: number; suffix?: string; lowerIsBetter?: boolean;
}) {
  const { lang } = useLang();
  const fr = lang !== "en";
  const better = lowerIsBetter ? good <= base : good >= base;
  return (
    <div className="rounded-lg border border-white/10 bg-white/[0.02] p-3">
      <p className="text-[11px] text-slate-500">{label}</p>
      <p className={`mt-1 text-xl font-semibold ${better ? "text-emerald-300" : "text-slate-200"}`}>
        {good}{suffix}
      </p>
      <p className="text-[11px] text-slate-500">{fr ? "glouton" : "greedy"} {base}{suffix}</p>
    </div>
  );
}
