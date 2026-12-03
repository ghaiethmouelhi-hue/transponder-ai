# Transponder AI — Plateforme de Maintenance Prédictive & Détection d'Anomalies
### Présentation projet — 13 slides + notes de prise de parole

---

## Slide 1 — Titre

**Transponder AI — Plateforme de Maintenance Prédictive & Détection d'Anomalies**

*De la donnée Excel brute à la décision de maintenance*

Stack : React 18 + TypeScript · FastAPI · scikit-learn

> **Notes :** Bonjour. Aujourd'hui je vous présente Transponder AI, une plateforme web qui transforme des fichiers Excel bruts de transpondeurs en recommandations de maintenance priorisées. Le tout full-stack : React côté client, FastAPI côté serveur, scikit-learn pour le machine learning.

---

## Slide 2 — Le problème

- Parc de transpondeurs industriels (batterie, communication, resets)
- Aucune vision consolidée : données éparpillées dans **18 feuilles Excel**, valeurs manquantes, doublons
- Maintenance **réactive** → arrêts non planifiés, coût élevé
- **Objectif** : détecter tôt les comportements anormaux et prioriser les contrôles

> **Notes :** Le point de départ est un problème industriel classique. Les données existent, mais elles sont dispersées sur 18 feuilles Excel, avec des colonnes incohérentes, des doublons et des valeurs manquantes. Résultat : personne n'a une vue d'ensemble, et l'intervention se fait après la panne. L'objectif est de passer d'une maintenance réactive à une maintenance proactive : détecter les écarts anormaux tôt, et dire au technicien quoi contrôler en premier.

---

## Slide 3 — Ce que fait la plateforme

1. **Ingeste & nettoie** les fichiers Excel multi-feuilles (harmonisation, déduplication, filtre d'invalidité)
2. **Détecte les anomalies** avec un modèle **Isolation Forest** (non supervisé) entraîné sur le parc réel
3. **Score d'anomalie 0–100** → 5 niveaux : Normal / Low / Medium / High / Critical
4. **Moteur de diagnostic par règles** (tension, No Ack, retransmissions, resets, consommation) → **solution de maintenance proposée**
5. **Exports** Excel/CSV + **rapport PDF** par transpondeur
6. Interface dark premium, **FR/EN**, seuils configurables

> **Notes :** La chaîne complète en 6 étapes : ingestion et nettoyage automatiques du Excel ; détection d'anomalies par Isolation Forest entraîné sur les données réelles du parc ; un score de 0 à 100 traduit en 5 niveaux de risque ; un moteur de règles techniques qui transforme le score en diagnostic + solution concrète ; des exports Excel/CSV et un rapport PDF par transpondeur ; enfin une interface professionnelle bilingue français/anglais avec des seuils que l'utilisateur peut modifier.

---

## Slide 4 — Architecture

```
React (Vite/Tailwind) → API FastAPI → Data Processing (pandas)
                                  → ML Model (IsolationForest + StandardScaler, joblib)
                                  → Diagnostic Engine (règles) → Dashboard / PDF
```

| Couche | Stack |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind 4, Recharts, Lucide |
| Backend | FastAPI, Pandas, NumPy, OpenPyXL |
| ML | scikit-learn IsolationForest, 7 features, modèle sérialisé |
| Rapports | ReportLab (PDF) |

> **Notes :** L'architecture est en 3 couches bien séparées. Le frontend React/Vite/Tailwind appelle une API FastAPI. Côté serveur, le pipeline pandas nettoie les données, le modèle ML calcule les scores, le moteur de règles produit les diagnostics, et le tout est servi au dashboard ou converti en PDF via ReportLab. Cette séparation est importante : chaque couche est remplaçable indépendamment.

---

## Slide 5 — Données & pipeline

- **4 745 lignes**, 18 feuilles, 22 doublons supprimés → **4 723 lignes propres**
- **377 lignes invalides** exclues et comptées séparément (traçabilité)
- Split : **3 479 train / 870 holdout / 374 exclues**
- **7 features** : `energy_mah`, `battery_voltage`, `no_ack_ratio`, `retrans_ratio`, `resets`, `events`, `timing_packets`

> **Notes :** Côté données, le pipeline part de 4 745 lignes réparties sur 18 feuilles. Après nettoyage et déduplication, il reste 4 723 lignes exploitables. 377 lignes invalides ne sont pas silencieusement jetées : elles sont exclues et comptées séparément dans le dashboard, pour la traçabilité. Le jeu est ensuite scindé en 3 479 lignes d'entraînement et 870 de holdout. Le modèle repose sur 7 features : énergie, tension batterie, et les ratios de communication No Ack et retransmissions, plus les resets, événements et paquets de timing.

---

## Slide 6 — Modèle & évaluation (honnêteté méthodologique)

- IsolationForest, contamination 0.3, seuils **statistiques appris** (IQR/MAD, percentiles)
- **Stabilité K-Fold** : taux d'anomalies 30,1 % ± 1,7 pt (écart faible → modèle stable)
- Holdout : 33,8 %
- ⚠️ **Aucun label de panne dans le dataset** → c'est de la **détection d'anomalies**, pas de la prédiction de pannes. L'app ne prétend pas le contraire, et l'évaluation mesure la **stabilité**, pas une accuracy.

> **Notes :** Point méthodologique crucial, et je tiens à être transparent. Le dataset ne contient aucune colonne "défaillance réelle" : on ne sait pas quels transpondeurs ont réellement tombé en panne. Donc le modèle est non supervisé — il apprend le comportement normal du parc et signale les écarts. L'évaluation K-Fold montre que le taux d'anomalies détectées est stable à ±1,7 point entre les folds, ce qui valide la cohérence du modèle, mais ce n'est PAS une accuracy de prédiction de pannes. Les diagnostics produits sont des hypothèses à vérifier, pas des causes certaines. Nous affichons cette limite dans l'application elle-même.

---

## Slide 7 — Score de santé & règles

```
Santé = 100 − (Σ pondération des risques / effectif) × 100
Critical 1,0 · High 0,6 · Medium 0,3 · Low 0,1
```

Seuils par défaut (re-scorables dans Settings) : tension < 3,40 V · No Ack/Events ≥ 0,5 · Retrans/Events ≥ 2,0 · resets ≥ 16 · conso > 1,5 × médiane du parc.
Formule affichée en clair sur le dashboard → **zéro facteur caché**.

> **Notes :** Le score de santé du parc est calculé avec une formule simple et affichée en toutes lettres sur le dashboard : on pondère chaque niveau de risque — 1,0 pour Critical, 0,6 pour High, 0,3 pour Medium, 0,1 pour Low — on divise par l'effectif, et on soustrait de 100. Les seuils de détection, comme la tension sous 3,40 V ou plus de 16 resets, sont modifiables depuis la page Settings, et tout le parc est re-scoré immédiatement. Aucun facteur caché : c'est un choix de design, pour que les utilisateurs industriels puissent faire confiance au chiffre.

---

## Slide 8 — Démonstration (8 pages)

1. **Dashboard** — KPI, score de santé, risque/segments, top 10, distributions batterie & énergie
2. **Monitoring** — recherche, filtres segment/risque, tri, pagination
3. **AI Diagnostic** — détail d'un transpondeur, facteurs IA, diagnostic + solution, comparaison aux pairs, PDF
4. **AI Model Training** — features, paramètres, Train / Evaluate / Retrain
5. **Data Import** — import Excel → vérif → nettoyage → aperçu → analyse → export
6. **Maintenance Recommendations** — liste priorisée des transpondeurs à contrôler
7. **Settings** — seuils ; intégrations PLC/MES/SCADA affichées *non connectées* (non implémentées)
8. **About**

> **Notes :** La démo suit le parcours utilisateur réel. On commence sur le Dashboard avec les KPI globaux et le score de santé. Ensuite le Monitoring pour explorer le parc avec recherche et filtres. La page AI Diagnostic montre le détail d'un transpondeur : ses données, les facteurs qui ont déclenché l'anomalie, le diagnostic et la solution proposée, avec comparaison à des transpondeurs similaires et export PDF. La page Training permet de ré-entraîner le modèle. L'Import gère l'upload de nouveaux fichiers Excel. Recommendations donne la liste priorisée à contrôler. Enfin Settings pour les seuils — notez que les intégrations PLC/MES/SCADA y figurent explicitement comme "non connectées" car elles ne sont pas implémentées : nous ne voulons pas laisser croire qu'elles le sont.

---

## Slide 9 — API (14 endpoints)

`GET /api/dashboard` · `/segments` · `/transponders` (search/segment/risk/sort/page) · `/{id}` ·
`POST /model/train` · `/model/evaluate` · `GET /model/info` · `GET /recommendations` ·
`POST /import` · `GET /analyses` · `POST /analyses/{id}/activate` · `GET /export` · `GET /report/pdf` · `GET|POST /config`

> **Notes :** L'API expose 14 endpoints REST documentés automatiquement sur /docs. On retrouve la lecture du dashboard et des transpondeurs avec pagination et filtres, l'entraînement et l'évaluation du modèle, les recommandations, l'import multipart de fichiers, l'historique des analyses avec activation, les exports, le rapport PDF, et la configuration des seuils. Tout est consommé par le frontend via un client API typé en TypeScript.

---

## Slide 10 — Validation & qualité

- 4 fichiers de tests : `test_unit.py`, `test_processing.py`, `test_api.py`, `test_integration.py`, + `stat_analysis.py`
- Documentation complète : `README.md`, `DELIVERY_NOTE.md`, `PUBLIC_DELIVERY_README.md`
- Lancement simplifié : `start-backend.bat` / `start-frontend.bat`
- Modèle ré-entraînable en CLI : `python -m app.train --file VOTREFICHIER.xlsx`

> **Notes :** La qualité de livraison a été prise au sérieux : des tests unitaires, des tests du pipeline de traitement, des tests d'API et des tests d'intégration, plus un script d'analyse statistique. La documentation couvre le README complet, une note de livraison listant ce qui est inclus/exclu, et un guide d'installation rapide. Le lancement se fait en deux scripts .bat. Et le modèle se ré-entraîne en ligne de commande sur n'importe quel fichier Excel respectant le schéma.

---

## Slide 11 — Limites & conformité

- **`ACT.xlsx` exclu de la livraison publique** (confidentialité industrielle) — chacun fournit son jeu de données
- Diagnostics = **hypothèses à vérifier**, pas causes certaines
- PLC / MES / SCADA : **pas implémentées**, affichées honnêtement dans l'UI
- Prêt pour une vraie BDD : remplacer `data_processing.load_excel` suffit (TimescaleDB/InfluxDB)

> **Notes :** Nos limites sont assumées. Le fichier de données réelles ACT.xlsx n'est pas livré pour des raisons de confidentialité : chaque utilisateur fournit son propre Excel. Les diagnostics restent des hypothèses à valider sur le terrain. Les intégrations PLC/MES/SCADA ne sont pas implémentées et l'interface le dit clairement. Enfin, l'architecture isole le chargement des données dans une seule fonction, donc migrer vers une base temps réel comme TimescaleDB ou InfluxDB ne demande de modifier qu'un seul point du code.

---

## Slide 12 — Perspectives

- Supervision : ajouter des labels de panne réels → passage à de la **prédiction** (survie, time-to-failure)
- Intégration historique temporelle (IoT/SCADA) pour tendances par transpondeur
- Déploiement Docker + base temps réel
- Alerting (email/webhook) sur seuil Critical

> **Notes :** Pour la suite, la priorité est d'obtenir des labels de panne réels : avec un historique d'échecs, on pourrait passer de la détection d'anomalies à de la vraie prédiction de temps avant panne. Ensuite, brancher un historique temporel IoT/SCADA pour suivre l'évolution de chaque transpondeur, containeriser le déploiement en Docker avec une base temps réel, et ajouter des alertes automatiques email ou webhook dès qu'un transpondeur atteint le niveau Critical.

---

## Slide 13 — Conclusion

**Une plateforme complète, honnête et démontrable** : de l'Excel brut au rapport de maintenance priorisé, avec un modèle stable, des seuils transparents et une UI professionnelle FR/EN — tout en assumant clairement ses limites méthodologiques.

> **Notes :** Pour conclure, Transponder AI couvre toute la chaîne : de l'Excel brut jusqu'au rapport de maintenance priorisé, avec un modèle statistiquement stable, des seuils et une formule transparents, et une interface professionnelle en français et anglais. Et surtout, elle le fait en assumant honnêtement ses limites méthodologiques. Je suis maintenant prêt à répondre à vos questions.
