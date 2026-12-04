# Transponder AI – Predictive Maintenance Platform

**Intelligent Predictive Maintenance & Anomaly Detection Platform** — plateforme web d'analyse et de détection d'anomalies pour les transpondeurs, basée sur des données réelles ou de démonstration.

---

## 1. Ce que fait la plateforme

- Lit, harmonise et nettoie des fichiers Excel (multi-feuilles) contenant des données de transpondeurs.
- Détecte les comportements anormaux des transpondeurs avec un modèle **Isolation Forest** entraîné sur vos données.
- Calcule un **score d'anomalie** (0–100) et un **niveau de risque** : Normal / Low Risk / Medium Risk / High Risk / Critical (seuils configurables dans l'app).
- Fait passer un **moteur de diagnostic par règles** (tension basse, No Ack élevé, retransmissions, resets, consommation) et propose des **solutions de maintenance**.
- Permet d'importer de nouveaux fichiers Excel, d'exporter les diagnostics (Excel / CSV), de générer un **rapport PDF de maintenance** et de configurer les seuils.
- Interface premium dark-mode en **français / anglais**.

---

## 2. Limites méthodologiques (important)

Le jeu de données utilisé pour l'entraînement **ne contient aucun label de panne** : il n'y a pas de colonne "défaillance réelle", ni d'historique chronologique individuel. En toute honnêteté méthodologique :

- Le modèle est un modèle de **détection d'anomalies non supervisée** (IsolationForest). Il apprend le comportement typique du parc et signale les écarts — il ne **prédit pas de pannes réelles** et l'application ne prétend pas le contraire.
- L'évaluation est une **vérification de stabilité K-Fold** (de la cohérence du taux d'anomalies entre folds), pas de l'accuracy sur des pannes.
- Les diagnostics sont des **hypothèses à vérifier** (règles techniques), jamais des causes certaines.
- Les lignes avec données manquantes ou invalides sont exclues du scoring et comptées séparément dans le tableau de bord.

---

## 3. Architecture

```
Frontend React → API FastAPI → Data Processing → ML Model → Diagnostic Engine → Dashboard
```

| Couche | Stack |
|---|---|
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS 4 + Recharts + Lucide |
| Backend  | Python FastAPI + Pandas + NumPy + OpenPyXL |
| ML       | scikit-learn IsolationForest + StandardScaler, modèle sérialisé en joblib |
| Rapports | ReportLab (PDF) |

---

## 4. Installation

Python ≥ 3.10 requis.

```bash
# backend
cd backend
pip install -r requirements.txt

# frontend
cd ../frontend
npm install
```

## 5. Lancement

```bash
# terminal 1 — backend (une première fois, le modèle est entraîné automatiquement si absent)
cd backend
python -m uvicorn app.main:app --port 8000
# API docs: http://localhost:8000/docs

# terminal 2 — frontend
cd ../frontend
npm run dev
# ouvrir http://localhost:5173
```

Entraîner / ré-entraîner le modèle en ligne de commande (utile aussi pour la première mise en place) :

```bash
cd backend
python -m app.train                      # lit le fichier de données, nettoie et sauvegarde le modèle
python -m app.train --file VOTREFICHIER.xlsx
```

## 6. Pages

| Page | Contenu |
|---|---|
| **Dashboard** | KPI (total, normaux, anomalies, risque élevé, invalides, score de santé — méthode affichée), risque/segments/top 10, distributions batterie & énergie |
| **Transponder Monitoring** | tableau interactif : recherche, filtre segment & risque, tri (score / tension / énergie), pagination, ligne cliquable |
| **AI Diagnostic** | détail d'un transpondeur : données techniques, analyse IA (facteurs), diagnostic + solution, comparaison avec transpondeurs similaires, rapport PDF |
| **AI Model Training** | lignes utilisées / exclues, features, paramètres, dernier entraînement, boutons Train / Evaluate / Save / Retrain |
| **Data Import** | import Excel → vérification structure → nettoyage → aperçu → analyse IA → export Excel/CSV ; historique des analyses activables |
| **Maintenance Recommendations** | liste priorisée des transpondeurs à contrôler : type d'anomalie, diagnostic, solution |
| **Optimisation** | plan d'intervention MILP (PuLP/CBC) : sélection sous budget et capacité, échéances par risque, comparaison avec une heuristique gloutonne |
| **Settings** | seuils configurables (tension, ratios, resets, niveaux de risque) ; état des intégrations PLC/MES/SCADA (affichées **non connectées** : elles ne sont pas implémentées) |
| **About** | informations sur l'application, stack technique, avertissements |

## 7. API principale

`GET /api/dashboard` · `GET /api/segments` · `GET /api/transponders?search=&segment=&risk=&sort=&order=&page=&size=` ·
`GET /api/transponders/{id}` · `POST /api/model/train` · `POST /api/model/evaluate` · `GET /api/model/info` ·
`GET /api/recommendations` · `POST /api/import` (multipart) · `GET /api/analyses` · `POST /api/analyses/{id}/activate` ·
`GET /api/export?fmt=xlsx\|csv` · `GET /api/report/pdf?transponder=` · `GET\|POST /api/config` ·
`GET /api/optimize/constraints` · `POST /api/optimize/schedule`

## 8. Méthode de calcul du score de santé

```
Santé = 100 − (Σ pondération des niveaux de risque / effectif) × 100
pondérations : Critical 1,0 · High Risk 0,6 · Medium Risk 0,3 · Low Risk 0,1
```
Formule affichée en toutes lettres sur le tableau de bord (méthode transparente, aucun facteur caché).

## 9. Risque & thresholds par défaut

Tension < **3,40 V** → hypothèse de dégradation batterie · No Ack/Events ≥ **0,5** → problème de communication ·
Retrans/Events ≥ **2,0** → instabilité de transmission · resets ≥ **16** → instabilité appareil ·
consommation > **1,5 ×** médiane du parc. Modifiables sur la page Settings (les seuils rescorent le parc).

## 10. Base de données / intégrations futures

L'architecture isole le traitement de données (pandas → API) ; remplacer le chargement
`dataset.pkl` par une base (TimescaleDB, InfluxDB…) ne concerne que `data_processing.load_excel`.
Les intégrations PLC / MES / SCADA ne sont **pas implémentées** et l'interface les présente
explicitement comme non connectées.

## 11. Données et confidentialité

**ATTENTION :** Le fichier `ACT.xlsx` contenant des données réelles n'est **pas inclus** dans cette version de livraison publique. Vous devez fournir votre propre fichier de données Excel pour entraîner le modèle.

Si vous publiez ce projet, assurez-vous que vos données ne contiennent pas d'informations industrielles sensibles. Une version de démonstration avec des données synthétiques peut être générée si nécessaire.

---

## 12. Déploiement en ligne (Docker / Render)

Le dépôt fournit un `Dockerfile` (build du frontend React + backend FastAPI dans une
seule image) et un `render.yaml` prêt pour un déploiement gratuit sur Render :

1. Sur https://render.com, **New → Blueprint**, connecter ce dépôt GitHub.
2. Render lit `render.yaml` et construit l'image Docker.
3. L'application est servie sur une URL unique (`https://<service>.onrender.com`) :
   le frontend et l'API `/api` partagent la même origine (pas de CORS à configurer).

En l'absence de `ACT.xlsx` (données confidentielles, non versionnées), le backend
démarre automatiquement sur un **jeu de démonstration synthétique** clairement
identifié dans `backend/app/demo.py` — il ne s'agit pas des données réelles.

## 13. Optimisation des interventions (Recherche Opérationnelle)

La page **Optimisation** ajoute une couche de décision au-dessus du scoring : elle choisit
*quels* transpondeurs réparer et *quel jour*, sous contraintes de ressources.

- **Modèle** : programme linéaire en nombres entiers (PLNE) résolu par **CBC** via **PuLP**
  (`backend/app/optimization.py`).
- **Variables** : `x[i,t] ∈ {0,1}` (intervention `i` planifiée le jour `t`), `y[i] ∈ {0,1}`
  (appareil sélectionné).
- **Objectif** : maximiser la priorité couverte `Σ p_i·y_i`, avec une légère pénalité pour
  planifier tôt (`− ε·Σ t·x[i,t]`).
- **Contraintes** : une intervention par appareil sélectionné, échéances dures par niveau de
  risque, capacité journalière `techniciens × heures`, budget pièces détachées.
- **Comparaison** : chaque plan est confronté à une **heuristique gloutonne** (priorité
  décroissante, premier créneau libre) pour chiffrer l'apport de l'optimisation exacte
  (interventions, priorité couverte, heures, coût).

Exemple (30 candidats, 2 techniciens × 8 h, budget 2 500 EUR) : MILP **20 interventions /
63 %** de priorité couverte contre glouton **15 / 57 %**, pour un même budget.

---