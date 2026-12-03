import { Link, useParams } from "react-router-dom";
import { Activity, FileText, Github, Globe, Linkedin, User, Layers, ShieldAlert } from "lucide-react";
import { Card, SectionTitle, StatCard, Button } from "../components/Ui";

export default function About() {
  const LINKEDIN_URL = "https://www.linkedin.com/in/ghaith-mouelhi-a5b668278/";
  const GITHUB_URL = "https://github.com/ghaiethmouelhi-hue/cnc-predictive-maintenance";
  const PORTFOLIO_URL = "https://ghaieth-mouelhi.netlify.app/";

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      {/* Header */}
      <header className="flex items-center gap-3">
        <Activity className="text-cyan-400" size={28} />
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Transponder AI</h1>
          <p className="text-sm text-slate-500">Predictive Maintenance Platform</p>
        </div>
      </header>

      {/* Developer Profile Card */}
      <Card>
        <div className="flex flex-col lg:flex-row items-center gap-6 p-6">
          <div className="w-20 h-24 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center text-white text-3xl font-bold">
            G
          </div>
          <div className="flex-1">
            <div className="flex flex-col lg:flex-row items-center gap-4">
              <h2 className="text-2xl font-bold text-slate-100">Ghaïeth Mouelhi</h2>
              <span className="text-cyan-400 font-semibold text-sm">Electrical Automation Engineering Student</span>
            </div>
            <div className="mt-2 text-sm text-slate-400">
              AI &amp; Industrial Automation · Maintenance prédictive · Transponders AI
            </div>
          </div>
          <div className="flex gap-2">
            <Button onClick={() => window.open(LINKEDIN_URL, "_blank")} variant="ghost">
              <Linkedin size={16} />
              LinkedIn
            </Button>
            <Button onClick={() => window.open(GITHUB_URL, "_blank")} variant="ghost">
              <Github size={16} />
              GitHub
            </Button>
            <Button onClick={() => window.open(PORTFOLIO_URL, "_blank")} variant="ghost">
              <Globe size={16} />
              Portfolio
            </Button>
          </div>
        </div>
      </Card>

      {/* Project Info */}
      <Card>
        <SectionTitle>Projet — Transponder AI</SectionTitle>
        <div className="space-y-4 text-sm text-slate-300 leading-relaxed">
          <div className="flex items-start gap-3">
            <Layers className="text-cyan-400 size={16}" />
            <div className="flex-1">
              <div className="font-semibold text-slate-100">Plateforme de maintenance prédictive</div>
              <div className="text-slate-400 text-sm">
                Application de détection d'anomalies pour les transpondeurs industriels, basée sur un modèle
                Isolation Forest non supervisé. Permet l'analyse de fichiers Excel, le scoring de risque, et la
                génération de diagnostics de maintenance.
              </div>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <ShieldAlert className="text-cyan-400 size={16}" />
            <div className="flex-1">
              <div className="font-semibold text-slate-100">Stack technique</div>
              <div className="text-slate-400 text-sm">
                React 18 · TypeScript · Vite · Tailwind CSS · FastAPI · scikit-learn · Pandas · ReportLab
              </div>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <FileText className="text-cyan-400 size={16}" />
            <div className="flex-1">
              <div className="font-semibold text-slate-100">Fonctionnalités</div>
              <div className="text-slate-400 text-sm">
                Détection d'anomalies · Score de risque · Diagnostic IA · Export Excel/PDF · Configuration des seuils · Historique des analyses
              </div>
            </div>
          </div>
        </div>
      </Card>

      {/* Disclaimer */}
      <Card className="surface border-red-900/30 bg-red-900/10 px-4 py-3 text-sm text-red-400">
        <p className="font-semibold mb-2">Ce modèle détecte des comportements anormaux, pas des pannes confirmées.</p>
        <p className="mb-0">
          Aucun label de défaillance n'existe dans les données utilisées pour l'entraînement. Le modèle signale
          des écarts par rapport au comportement typique du parc. Les diagnostics générés sont des
          <strong>hypothèses à vérifier</strong> par un technicien qualifié, jamais des causes certaines de panne.
          Ce logiciel est un outil d'aide à la décision, pas un système de maintenance certifié.
        </p>
      </Card>
    </div>
  );
}
