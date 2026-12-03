# Transponder AI – Predictive Maintenance Platform

Application de maintenance prédictive industrielle pour l'analyse de transpondeurs.
Version publique — sans données sensibles.

## Prérequis

- Python 3.10+
- Node.js 18+

## Installation rapide

```bash
# 1. Backend
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --port 8000

# 2. Frontend (nouveau terminal)
cd ../frontend
npm install
npm run dev
```

Puis ouvrez http://localhost:5173

## Données

Le fichier de données (`ACT.xlsx`) n'est pas inclus dans cette version publique. Vous devez fournir votre propre fichier Excel contenant les colonnes suivantes :

- Transponder ID
- Segment ID
- Segment POS
- Switch State
- Registration Date
- Production Data
- Energy consumption [mAh]
- Battery voltage [V]
- Product Revision
- Events
- No Ack events
- Timing packets
- Resets
- Retransmissions

## Licence et confidentialité

Ce projet est fourni à titre de démonstration technique. Aucune donnée industrielle sensible n'est incluse. Avant toute publication ou déploiement en production, vérifiez que vos données d'entraînement ne contiennent pas d'informations confidentielles.