import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell, Moon, Sun, Search, UserRound, Languages, X } from "lucide-react";
import { api, Risk } from "../api";
import { useLang } from "../i18n";
import { useTheme } from "../theme";
import { RiskBadge } from "./Ui";

interface Hit { transponder_id: string; segment_id?: string; segment_pos?: string; risk_level: Risk; anomaly_score: number }

export default function Header() {
  const { t, lang, set } = useLang();
  const { theme, toggle } = useTheme();
  const nav = useNavigate();
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<Hit[]>([]);

  useEffect(() => {
    if (!q) { setHits([]); return; }
    const id = setTimeout(() => {
      api<Hit[]>(`/search?q=${encodeURIComponent(q)}`)
        .then(setHits).catch(() => setHits([]));
    }, 200);
    return () => clearTimeout(id);
  }, [q]);

  const goto = (id: string) => { setQ(""); setHits([]); nav(`/transponder/${id}`); };

  return (
    <header className="appheader sticky top-0 z-40 flex items-center gap-3 border-b border-white/10 bg-black/30 px-6 py-3">
      <div className="relative hidden max-w-md flex-1 md:block">
        <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
        <input
          value={q} onChange={(e) => setQ(e.target.value)}
          placeholder="Recherche globale — ID ou POS…"
          className="w-full rounded-md border border-white/10 bg-white/5 py-2 pl-9 pr-3 text-sm outline-none placeholder:text-slate-500 focus:border-white/20"
        />
        {q && hits.length > 0 && (
          <div className="absolute mt-2 w-full overflow-hidden rounded-md border border-white/10 bg-white/5">
            {hits.map((h) => (
              <button key={h.transponder_id} onClick={() => goto(h.transponder_id)}
                className="flex w-full items-center justify-between px-4 py-2.5 text-sm hover:bg-white/5">
                <span className="id-mono text-slate-200">{h.transponder_id}</span>
                <span className="flex items-center gap-3 text-xs text-slate-500">
                  {h.segment_pos} <RiskBadge level={h.risk_level} small />
                </span>
              </button>
            ))}
          </div>
        )}
        {q && hits.length === 0 && (
          <div className="absolute mt-2 w-full rounded-md border border-white/10 bg-white/5 px-4 py-3 text-sm text-slate-500">—</div>
        )}
      </div>
      <div className="flex-1 hidden sm:block" />

      <NotificationBell />

      <button onClick={() => set(lang === "fr" ? "en" : "fr")}
        title={lang === "fr" ? "English" : "Français"}
        className="rounded-md border border-white/10 p-2.5 text-slate-400 transition hover:border-white/20 hover:text-slate-200">
        <Languages size={17} />
      </button>
      <button onClick={toggle}
        title={theme === "dark" ? t("lightMode") : t("darkMode")}
        className="rounded-md border border-white/10 p-2.5 text-slate-400 transition hover:border-white/20 hover:text-slate-200">
        {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
      </button>

      <div className="flex items-center gap-2.5 rounded-md border border-white/10 px-3 py-1.5">
        <div className="rounded-md bg-white/5 p-1.5 text-slate-950">
          <UserRound size={15} />
        </div>
        <div className="hidden text-xs leading-tight lg:block">
          <div className="font-semibold">{t("profile")}</div>
          <div className="text-[10px] text-slate-500">Transponder AI · local</div>
        </div>
      </div>
    </header>
  );
}

function NotificationBell() {
  const { t } = useLang();
  const [crit, setCrit] = useState<Hit[]>([]);
  const [open, setOpen] = useState(false);
  const [seen, setSeen] = useState<string | null>(() => sessionStorage.getItem("dta-seen"));

  useEffect(() => {
    const load = () => api<{ items: Hit[] }>("/recommendations?risk=Critical&limit=25")
      .then((r) => setCrit(r.items))
      .catch(() => {});
    load();
    const id = setInterval(load, 30000);
    return () => clearInterval(id);
  }, []);

  const unseen = seen === null || crit.some((h) => h.transponder_id > (seen ?? ""));

  return (
    <div className="relative">
      <button onClick={() => { setOpen(!open); if (crit.length) { sessionStorage.setItem("dta-seen", crit.map((c) => c.transponder_id).sort().join(",")); setSeen(crit.map((c) => c.transponder_id).sort().join(",")); } }}
        className="relative rounded-md border border-white/10 p-2.5 text-slate-400 transition hover:border-white/20 hover:text-slate-200">
        <Bell size={17} />
        {unseen && crit.length > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 text-[9px] font-bold text-white">
            {crit.length}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 z-50 mt-2 w-80 overflow-hidden rounded-md border border-white/10 bg-white/5 shadow-md">
          <div className="flex items-center justify-between border-b border-white/10 px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
            {t("notifications")}
            <X size={14} className="cursor-pointer" onClick={() => setOpen(false)} />
          </div>
          {crit.length === 0 ? (
            <div className="px-4 py-4 text-sm text-slate-500">{t("noNotifications")}</div>
          ) : crit.slice(0, 6).map((h) => (
            <div key={h.transponder_id} className="flex items-center justify-between border-b border-white/10 px-4 py-2.5 text-sm">
              <span className="id-mono text-slate-300">{h.transponder_id}</span>
              <div className="flex items-center gap-2">
                <span className="text-xs text-slate-500">{h.anomaly_score.toFixed(0)}</span>
                <RiskBadge level={h.risk_level} small />
              </div>
            </div>
          ))}
          {crit.length > 6 && <div className="px-4 py-2 text-xs text-slate-500">+{crit.length - 6} autres…</div>}
        </div>
      )}
    </div>
  );
}
