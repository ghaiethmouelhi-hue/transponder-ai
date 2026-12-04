import { LayoutDashboard, Activity, ChartLine, Cpu, FileText, Layers, Activity as ActivityIcon, Database, Wrench, ShieldAlert, Sun, Moon, Languages, Info, Sigma } from "lucide-react";
import { Link, Outlet, useLocation } from "react-router-dom";
import { useTheme } from "./theme";
import { useLang } from "./i18n";
import Header from "./components/Header";

type NavItem = { to: string; label: string; icon: React.ComponentType<any> };

const NAV: NavItem[] = [
  { to: "/", label: "dashboard", icon: LayoutDashboard },
  { to: "/monitoring", label: "monitoring", icon: Activity },
  { to: "/ai", label: "ai_center", icon: Cpu },
  { to: "/transponder/:id", label: "diagnostic", icon: ShieldAlert },
  { to: "/recommendations", label: "recommendations", icon: Wrench },
  { to: "/optimization", label: "optimization", icon: Sigma },
  { to: "/training", label: "training", icon: ChartLine },
  { to: "/import", label: "import", icon: Layers },
  { to: "/settings", label: "settings", icon: Database },
  { to: "/about", label: "about", icon: Info },
];

function NavLinkItem({ item, active }: { item: NavItem; active: boolean }) {
  const { t } = useLang();
  const Icon = item.icon;
  const cls = `flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition all ${
    active ? "bg-white/5 border border-white/20 text-slate-200"
            : "text-slate-400 hover:bg-white/5 hover:border-white/10 hover:text-slate-200 border border-transparent"
  }`;
  return (
    <Link to={item.to} className={cls}>
      <Icon size={16} />
      <span>{t(item.label)}</span>
    </Link>
  );
}

export default function Shell() {
  const { t, lang, set } = useLang();
  const { theme, toggle } = useTheme();
  const location = useLocation();

  const isActive = (to: string) => location.pathname === to || (to !== "/" && location.pathname.startsWith(to.replace("/:id", "")));

  return (
    <div className="relative min-h-screen flex">
      <ThemeToggleFixed />
      <aside className="sidebar sticky top-0 z-20 h-screen w-64 shrink-0 border-r border-white/10 bg-black/30 p-5 flex flex-col hidden lg:flex">
        <div className="mb-8 flex items-center gap-3">
          <div className="rounded-md bg-white/5 p-2.5 text-slate-950">
            <ActivityIcon size={24} strokeWidth={2.2} />
          </div>
          <div>
            <div className="font-bold tracking-tight leading-tight">Transponder AI<br />Predictive Maintenance Platform</div>
            <div className="text-[10px] text-slate-400 tracking-tight mt-0.5">
              {lang === "fr" ? "Maintenance prédictive & IA" : "Predictive Maintenance & AI"}
            </div>
          </div>
        </div>
        <nav className="flex flex-col gap-1">
          {NAV.map((item) => (
            <NavLinkItem key={item.to} item={item} active={isActive(item.to)} />
          ))}
        </nav>
        <div className="mt-auto space-y-3">
          <button
            onClick={() => set(lang === "fr" ? "en" : "fr")}
            className="flex w-full items-center gap-2.5 rounded-md border border-white/10 px-3 py-2.5 text-xs text-slate-400 hover:border-white/20 hover:text-slate-200 transition"
          >
            <Languages size={14} />
            {lang === "fr" ? "English" : "Français"}
          </button>
          <button onClick={toggle}
            className="flex w-full items-center gap-2.5 rounded-md border border-white/10 px-3 py-2.5 text-xs text-slate-400 hover:border-white/20 hover:text-slate-200 transition"
          >
            {theme === "dark" ? <Sun size={14} className="text-#f59e0b" /> : <Moon size={14} className="text-#3b82f6" />}
            {theme === "dark" ? t("lightMode") : t("darkMode")}
          </button>
          <div className="text-[10px] leading-relaxed text-slate-600 p-2 rounded-md border border-white/10">
            PLC / MES / SCADA : <span className="text-amber-500">non connecté</span> — intégrations futures, non implémentées.
          </div>
        </div>
      </aside>

      <main className="flex-1 overflow-y-auto p-5 lg:p-8">
        <Header />
        <Outlet context={{}} />
      </main>

      <button className="lg:hidden fixed z-50 left-5 top-1/2 -translate-y-1/2 rounded-md border border-white/10 bg-black/30 px-3 py-2 text-sm text-slate-300 hover:border-white/20 hover:text-slate-200">
        ☰
      </button>
    </div>
  );
}

function ThemeToggleFixed() {
  const { theme, toggle } = useTheme();
  return (
    <button onClick={toggle}
      className="fixed z-50 left-5 bottom-6 lg:hidden rounded-md border border-white/10 bg-black/30 p-2.5 text-slate-400 hover:border-white/20 hover:text-slate-200 transition"
      title={theme === "dark" ? "Mode clair" : "Mode sombre"}>
      {theme === "dark" ? <Sun size={16} className="text-#f59e0b" /> : <Moon size={16} className="text-#3b82f6" />}
    </button>
  );
}
