import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, ArrowUpDown, ArrowLeft, ArrowRight, Download, Cpu } from "lucide-react";
import { api, Transponder, download } from "../api";
import { useLang } from "../i18n";
import { Card, RiskBadge, SectionTitle, Button, ErrorNote } from "../components/Ui";

const SIZE = 25;
const ORDER = ["Critical", "High Risk", "Medium Risk", "Low Risk", "Normal"] as const;

export default function Monitoring() {
  const { t } = useLang();
  const nav = useNavigate();
  const [items, setItems] = useState<Transponder[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [segments, setSegments] = useState<string[]>([]);
  const [search, setSearch] = useState("");
  const [segment, setSegment] = useState("all");
  const [risk, setRisk] = useState("all");
  const [sort, setSort] = useState("risk_score");
  const [order, setOrder] = useState<"asc" | "desc">("desc");
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const params = new URLSearchParams({ search, segment, risk, sort, order, page: String(page), size: String(SIZE) });

  useEffect(() => { api<string[]>("/segments").then(setSegments).catch(() => {}); }, []);
  useEffect(() => {
    setBusy(true);
    api<{ total: number; items: Transponder[] }>(`/transponders?${params}`)
      .then((d) => { setItems(d.items); setTotal(d.total); setBusy(false); })
      .catch((e) => { setError(String(e.message || e)); setBusy(false); });
  }, [search, segment, risk, sort, order, page]);

  const pages = Math.max(1, Math.ceil(total / SIZE));
  const handleSelect = (id: string, checked: boolean) => setSelected((s) => { const n = new Set(s); checked ? n.add(id) : n.delete(id); return n; });
  const toggleAll = (checked: boolean) => setSelected(checked ? new Set(items.map((i) => i.transponder_id)) : new Set());
  const isSelected = (id: string) => selected.has(id);
  const allSelected = items.length > 0 && items.every((i) => selected.has(i.transponder_id));

  const rowProps = (it: Transponder) => ({
    className: `hover:bg-white/5 transition-colors ${isSelected(it.transponder_id) ? "bg-white/10 border-l border-white/30" : ""}`,
    onClick: () => nav(`/transponder/${it.transponder_id}`),
  });

  if (error) return <ErrorNote message={error} />;

  return (
    <div className="space-y-5">
      <header className="flex items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Cpu className="text-cyan-400" size={20} /> {t("monitoring")}
          </h1>
          <p className="text-sm text-slate-500">{total.toLocaleString()} transpondeurs · {selected.size} sélectionné(s)</p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" onClick={() => selected.size ? download(`/export?fmt=xlsx&ids=${Array.from(selected).join(",")}`) : download("/export?fmt=xlsx")} disabled={busy}>
            <Download size={14} /> {t("exportXlsx")}
          </Button>
          <Button variant="ghost" onClick={() => download(`/report/pdf?ids=${Array.from(selected).join(",") || ""}`)} disabled={busy || selected.size === 0}>
            PDF {selected.size === 0 ? "(tous)" : ""}
          </Button>
        </div>
      </header>

      <div className="grid gap-3 rounded-md border border-white/10 bg-white/5 p-3">
        <div className="col-span-full md:col-span-4 lg:col-span-3">
          <input value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            placeholder={t("search")}
            className="input w-full" />
        </div>
        <div className="md:col-span-3 lg:col-span-2">
          <select value={segment} onChange={(e) => { setSegment(e.target.value as "all"); setPage(1); }}
            className="input w-full">
            <option value="all">{t("allSegments")}</option>
            {segments.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div className="md:col-span-3 lg:col-span-2">
          <select value={risk} onChange={(e) => { setRisk(e.target.value as "all"); setPage(1); }}
            className="input w-full">
            <option value="all">{t("allRisks")}</option>
            {ORDER.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </div>
        <div className="md:col-span-2 lg:col-span-1">
          <select value={sort} onChange={(e) => setSort(e.target.value)}
            className="input w-full">
            <option value="risk_score">{t("anomaly")}</option>
            <option value="resets">{t("resets")}</option>
            <option value="battery_voltage">{t("voltage")}</option>
            <option value="energy_mah">Énergie (mAh)</option>
          </select>
        </div>
        <div className="md:col-span-1 lg:col-span-1">
          <button onClick={() => setOrder(order === "desc" ? "asc" : "desc")}
            className="btn-ghost">
            {order === "desc" ? <ArrowUpDown size={13} /> : <ArrowUpDown size={13} rotate={180} />}
          </button>
        </div>
        {selected.size > 0 && (
          <div className="md:col-span-2 lg:col-span-2">
            <button onClick={() => toggleAll(false)} className="btn btn-ghost">
              Annuler sélection
            </button>
          </div>
        )}
      </div>

      {busy && <div className="flex justify-center py-6"><div className="h-1 w-48 rounded-full bg-white/5 overflow-hidden"><div className="h-full bg-slate-400" /></div></div>}

      <Card className="!p-0 overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-white/10 bg-white/5 text-[10px] uppercase tracking-[0.04em] text-slate-500">
              <th className="px-3 py-2.5 text-center"><input type="checkbox" checked={allSelected} onChange={(e) => toggleAll(e.target.checked)} className="rounded border-white/10 bg-white/5 text-cyan-400 focus:ring-slate-500" /></th>
              <th className="px-4 py-2.5 text-left font-medium">{t("transponderId")}</th>
              <th className="px-3 py-2.5 text-left font-medium">Segment</th>
              <th className="px-3 py-2.5 text-left font-medium">{t("segmentPos")}</th>
              <th className="px-3 py-2.5 text-right font-medium">{t("voltage")}</th>
              <th className="px-3 py-2.5 text-right font-medium">mAh</th>
              <th className="px-3 py-2.5 text-right font-medium">{t("events")}</th>
              <th className="px-3 py-2.5 text-right font-medium">{t("noAck")}</th>
              <th className="px-3 py-2.5 text-right font-medium">{t("resets")}</th>
              <th className="px-3 py-2.5 text-right font-medium">{t("retrans")}</th>
              <th className="px-3 py-2.5 text-right font-medium">{t("anomaly")}</th>
              <th className="px-3 py-2.5 text-right font-medium">{t("risk")}</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {items.length === 0 ? (
              <tr><td colSpan={12} className="px-4 py-12 text-center text-slate-500">{t("none")}</td></tr>
            ) : items.map((it) => (
              <tr key={it.transponder_id} {...rowProps(it)}>
                <td className="px-3 py-2 text-center"><input type="checkbox" checked={isSelected(it.transponder_id)} onChange={(e) => handleSelect(it.transponder_id, e.target.checked)} className="rounded border-white/10 bg-white/5 text-cyan-400 focus:ring-slate-500" /></td>
                <td className="px-4 py-2 id-mono text-cyan-300">{it.transponder_id}</td>
                <td className="px-3 py-2 text-slate-300">{it.segment_id}</td>
                <td className="px-3 py-2 id-mono text-slate-400 text-xs">{it.segment_pos}</td>
                <td className="px-3 py-2 text-right mono">{it.battery_voltage?.toFixed(3) ?? "—"}</td>
                <td className="px-3 py-2 text-right mono">{it.energy_mah ?? "—"}</td>
                <td className="px-3 py-2 text-right mono text-slate-400">{it.events?.toLocaleString() ?? "—"}</td>
                <td className="px-3 py-2 text-right mono text-slate-400">{it.no_ack_events?.toLocaleString() ?? "—"}</td>
                <td className="px-3 py-2 text-right mono text-slate-400">{it.resets ?? "—"}</td>
                <td className="px-3 py-2 text-right mono text-slate-400">{it.retransmissions?.toLocaleString() ?? "—"}</td>
                <td className="px-3 py-2 text-right mono">
                  <span className={it.risk_score! >= 70 ? "text-#ef4444 font-medium" : it.risk_score! >= 55 ? "text-#f59e0c font-medium" : "text-slate-400"}>
                    {it.risk_score?.toFixed(1) ?? "—"}
                  </span>
                </td>
                <td className="px-3 py-2 text-right"><RiskBadge level={it.risk_level} small /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      <div className="flex items-center justify-between text-sm text-slate-400 mt-2">
        <span className="text-xs">{total.toLocaleString()} résultats · Cliquez sur une ligne pour ouvrir le diagnostic IA</span>
        <div className="flex items-center gap-2">
          <Button variant="ghost" onClick={() => setPage(Math.max(1, page - 1))} disabled={page <= 1}>
            <ArrowLeft size={14} />
          </Button>
          <span className="tabular-nums">{t("page")} {page} / {pages}</span>
          <Button variant="ghost" onClick={() => setPage(Math.min(pages, page + 1))} disabled={page >= pages}>
            <ArrowRight size={14} />
          </Button>
        </div>
      </div>
    </div>
  );
}
