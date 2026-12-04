import { useState, type ReactNode } from "react";
import {
  Activity, FileText, Github, Globe, Linkedin, Layers, ShieldAlert,
  Cpu, Sigma, Gauge, Wrench, CheckCircle2, BarChart3, Share2, Repeat,
} from "lucide-react";
import { Card, SectionTitle, Button } from "../components/Ui";

function Step({ n, title, children }: { n: number; title: string; children: ReactNode }) {
  return (
    <div className="flex items-start gap-3">
      <div className="shrink-0 w-7 h-7 rounded-full bg-cyan-400/10 border border-cyan-400/30 text-cyan-300 text-xs font-bold flex items-center justify-center tabular-nums">
        {n}
      </div>
      <div className="flex-1">
        <div className="font-semibold text-slate-100">{title}</div>
        <div className="text-slate-400 text-sm leading-relaxed">{children}</div>
      </div>
    </div>
  );
}

function Avatar() {
  const srcs = ["/profile.jpg", "/profile.png", "/profile.jpeg", "/profile.webp"];
  const [i, setI] = useState(0);
  if (i >= srcs.length) {
    return (
      <div className="w-20 h-24 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center text-white text-3xl font-bold shrink-0">
        G
      </div>
    );
  }
  return (
    <img
      src={srcs[i]}
      alt="Ghaïeth Mouelhi"
      onError={() => setI((n) => n + 1)}
      className="w-20 h-24 rounded-xl object-cover border border-white/10 shrink-0"
    />
  );
}

function Bullet({ children }: { children: ReactNode }) {
  return (
    <li className="flex items-start gap-2">
      <span className="mt-1.5 h-1.5 w-1.5 rounded-full bg-cyan-400/70 shrink-0" />
      <span className="text-slate-400 text-sm leading-relaxed">{children}</span>
    </li>
  );
}

export default function About() {
  const LINKEDIN_URL = "https://www.linkedin.com/in/ghaith-mouelhi-a5b668278/";
  const GITHUB_URL = "https://github.com/ghaiethmouelhi-hue/transponder-ai";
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
          <Avatar />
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
            <Layers className="text-cyan-400" size={16} />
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
            <ShieldAlert className="text-cyan-400" size={16} />
            <div className="flex-1">
              <div className="font-semibold text-slate-100">Stack technique</div>
              <div className="text-slate-400 text-sm">
                React 18 · TypeScript · Vite · Tailwind CSS · FastAPI · scikit-learn · Pandas · ReportLab
              </div>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <FileText className="text-cyan-400" size={16} />
            <div className="flex-1">
              <div className="font-semibold text-slate-100">Fonctionnalités</div>
              <div className="text-slate-400 text-sm">
                Détection d'anomalies · Score de risque · Diagnostic IA · Export Excel/PDF · Configuration des seuils · Historique des analyses
              </div>
            </div>
          </div>
        </div>
      </Card>

      {/* Méthodologie — comment ça marche */}
      <Card>
        <SectionTitle>Méthodologie — comment fonctionne le projet</SectionTitle>
        <div className="space-y-4">
          <Step n={1} title="Import &amp; harmonisation">
            Lecture de toutes les feuilles d'un classeur Excel. Les en-têtes sont normalisés et les valeurs
            texte converties en nombres&nbsp;: <code className="text-cyan-300">"3,496V" → 3,496</code>,
            <code className="text-cyan-300 ml-1">"200mAh" → 200</code>. Les cellules <code className="text-cyan-300">INVALID</code> deviennent
            des valeurs manquantes, comptées séparément.
          </Step>
          <Step n={2} title="Nettoyage &amp; déduplication">
            Suppression des lignes vides, dédoublonnage par transpondeur (on conserve l'enregistrement le plus
            récent) et suivi du taux de données invalides pour ne jamais scorer une ligne incomplète.
          </Step>
          <Step n={3} title="Ingénierie des variables">
            7 variables par transpondeur&nbsp;: tension batterie, énergie consommée, ratio
            <span className="text-slate-300"> NoAck/événements</span>, ratio
            <span className="text-slate-300"> retransmissions/événements</span>, resets, nombre d'événements et
            paquets de timing.
          </Step>
          <Step n={4} title="Modèle non supervisé">
            Isolation Forest (400 arbres) précédé d'un StandardScaler, entraîné sur 80&nbsp;% des données et
            évalué sur les 20&nbsp;% restants. Le modèle apprend le comportement « normal » du parc.
          </Step>
          <Step n={5} title="Score de risque composite">
            60&nbsp;% score d'anomalie multivarié (0–100) + 40&nbsp;% score de règles univariées pondérées par leur
            rareté. Le score final est traduit en niveau&nbsp;: Normal, Low, Medium, High, Critical.
          </Step>
          <Step n={6} title="Diagnostic &amp; aide à la décision">
            Un moteur de règles techniques transforme les écarts en <span className="text-slate-300">hypothèses</span> de
            maintenance (tension basse, NoAck élevé, retransmissions, resets, surconsommation) avec une
            solution proposée, exportable en Excel/CSV/PDF.
          </Step>
          <Step n={7} title="Optimisation des interventions (PLNE)">
            Passage de la priorisation à la décision&nbsp;: un programme linéaire en nombres entiers
            (PuLP/CBC) sélectionne les interventions et les place sur l'horizon en maximisant la
            priorité couverte, sous contraintes de capacité journalière (techniciens × heures), de
            budget et d'échéances par niveau de risque. Le plan est comparé à une heuristique
            gloutonne pour chiffrer l'apport de l'optimisation exacte.
          </Step>
        </div>
      </Card>

      {/* Critères scientifiques */}
      <Card>
        <SectionTitle>
          <span className="flex items-center gap-2"><CheckCircle2 className="text-cyan-400" size={16} /> Critères scientifiques</span>
        </SectionTitle>
        <ul className="space-y-2">
          <Bullet>
            <strong className="text-slate-300">Détection non supervisée.</strong> Les données ne contiennent aucun
            label de défaillance&nbsp;: le modèle ne « prédit » pas une panne, il mesure un écart au comportement normal.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Absence de fuite de données.</strong> Le modèle et les seuils sont
            ajustés uniquement sur le jeu d'entraînement&nbsp;; l'évaluation se fait sur des données tenues à l'écart.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Validation par K-Fold (5 folds) + hold-out 20&nbsp;%.</strong> On mesure
            la <em>stabilité</em> du taux d'anomalies entre folds — pas une accuracy sur des pannes inexistantes.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Reproductibilité.</strong> Graine fixe (seed = 42) et pipeline
            déterministe&nbsp;: les mêmes données produisent les mêmes scores.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Explicabilité.</strong> Pour chaque appareil, l'app expose la
            contribution par variable et les règles déclenchées — aucune « boîte noire ».
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Seuils data-driven.</strong> Les seuils proviennent des percentiles et
            de l'écart interquartile (IQR) réels du parc, jamais de valeurs arbitraires.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Transparence &amp; humilité.</strong> Les formules (santé, risque,
            seuils) sont affichées&nbsp;; une anomalie statistique n'est pas une panne confirmée.
          </Bullet>
        </ul>
      </Card>

      {/* Méthodes de détection d'anomalies */}
      <Card>
        <SectionTitle>
          <span className="flex items-center gap-2"><Sigma className="text-cyan-400" size={16} /> Méthodes de détection d'anomalies</span>
        </SectionTitle>
        <div className="space-y-4 text-sm">
          <div className="flex items-start gap-3">
            <Cpu className="text-cyan-400 mt-0.5" size={16} />
            <div>
              <div className="font-semibold text-slate-100">Isolation Forest (multivarié)</div>
              <div className="text-slate-400 text-sm leading-relaxed">
                Chaque point est isolé par des partitions aléatoires&nbsp;: plus il est isolé rapidement, plus il est
                atypique. Méthode non supervisée, robuste aux données déséquilibrées et adaptée à un parc sans
                historique de pannes.
              </div>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <Gauge className="text-cyan-400 mt-0.5" size={16} />
            <div>
              <div className="font-semibold text-slate-100">Seuils univariés empiriques</div>
              <ul className="mt-1 space-y-1">
                <Bullet><span className="text-slate-300">Batterie&nbsp;:</span> borne basse IQR (Q1 − 1,5×IQR) + 5<sup>e</sup> percentile (alerte douce).</Bullet>
                <Bullet><span className="text-slate-300">Énergie&nbsp;:</span> 95<sup>e</sup> percentile (les 5&nbsp;% plus gros consommateurs).</Bullet>
                <Bullet><span className="text-slate-300">NoAck et retransmissions&nbsp;:</span> 95<sup>e</sup> percentile des ratios normalisés par le nombre d'événements.</Bullet>
                <Bullet><span className="text-slate-300">Resets&nbsp;:</span> 95<sup>e</sup> percentile (≈ 16 resets).</Bullet>
              </ul>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <BarChart3 className="text-cyan-400 mt-0.5" size={16} />
            <div>
              <div className="font-semibold text-slate-100">Score composite &amp; bandes de risque</div>
              <div className="text-slate-400 text-sm leading-relaxed">
                <code className="text-cyan-300">score = 0,6 × anomalie_IF + 0,4 × score_règles</code>, où chaque règle
                pèse <code className="text-cyan-300">−log(rarité)</code>. Les seuils de risque (q70 / q85 / q95) sont
                gelés à l'entraînement, puis traduits en Low / Medium / High / Critical.
              </div>
            </div>
          </div>
        </div>
      </Card>

      {/* Méthodes prédictives & statistiques */}
      <Card>
        <SectionTitle>
          <span className="flex items-center gap-2"><Share2 className="text-cyan-400" size={16} /> Méthodes prédictives &amp; statistiques</span>
        </SectionTitle>
        <ul className="space-y-2">
          <Bullet>
            <strong className="text-slate-300">Statistiques robustes&nbsp;:</strong> médiane, MAD, IQR et percentiles,
            peu sensibles aux valeurs extrêmes (contrairement à la moyenne et l'écart-type).
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Ratios normalisés&nbsp;:</strong> NoAck/événements et
            retransmissions/événements permettent de comparer des transpondeurs d'activité très différente.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Proxy de stabilité K-Fold&nbsp;:</strong> mesure la cohérence du taux
            d'anomalies entre les folds (indicateur de robustesse, pas une probabilité de panne).
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Score de santé du parc&nbsp;:</strong>{" "}
            <code className="text-cyan-300">100 − (Σ pondération des risques / effectif) × 100</code> avec
            Critical 1,0 · High 0,6 · Medium 0,3 · Low 0,1.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Diagnostic par règles techniques&nbsp;:</strong> tension basse,
            NoAck élevé, retransmissions, resets, surconsommation → hypothèses et solutions de maintenance
            priorisées.
          </Bullet>
          <Bullet>
            <strong className="text-slate-300">Frontière assumée&nbsp;:</strong> la démarche est « prédictive » au sens
            d'un écart au comportement normal, sans historique chronologique de pannes&nbsp;: pas de RUL (durée de
            vie restante) ni de probabilité de panne calibrée.
          </Bullet>
        </ul>
      </Card>

      {/* Disclaimer */}
      <Card className="surface border-red-900/30 bg-red-900/10 px-4 py-3 text-sm text-red-400">
        <p className="font-semibold mb-2 flex items-center gap-2">
          <Wrench size={15} /> Ce modèle détecte des comportements anormaux, pas des pannes confirmées.
        </p>
        <p className="mb-0">
          Aucun label de défaillance n'existe dans les données utilisées pour l'entraînement. Le modèle signale
          des écarts par rapport au comportement typique du parc. Les diagnostics générés sont des
          <strong> hypothèses à vérifier</strong> par un technicien qualifié, jamais des causes certaines de panne.
          Ce logiciel est un outil d'aide à la décision, pas un système de maintenance certifié.
        </p>
      </Card>

      {/* Footer note */}
      <div className="flex items-center justify-center gap-2 text-xs text-slate-500 pb-2">
        <Repeat size={13} />
        Projet éducatif — les méthodes, formules et limites sont volontairement explicitées pour l'apprentissage.
      </div>
    </div>
  );
}
