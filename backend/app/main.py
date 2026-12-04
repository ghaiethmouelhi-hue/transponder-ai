"""Transponder AI — FastAPI backend (statistically rigorous).

Principles:
- All thresholds are data-driven (robust statistics on ACT.xlsx), never arbitrary.
- Unsupervised Isolation Forest: no failure labels exist -> anomaly detection only.
- Train/test split + K-Fold stability evaluation; no data leakage.
- Statistical anomaly != confirmed failure: every diagnostic is a hypothesis.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import uuid
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, Body, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sklearn.model_selection import KFold

from . import demo as demo_mod
from . import diagnostics as dg
from . import ml as ml_mod
from . import optimization as opt_mod
from .data_processing import load_excel
from .pdf import maintenance_pdf, transponder_pdf

BASE = Path(__file__).resolve().parent.parent          # backend/
DATA_DIR = BASE / "data"
MODELS_DIR = BASE / "models"
DATASET_PATH = DATA_DIR / "dataset.pkl"
CONFIG_PATH = DATA_DIR / "config.json"
THRESH_PATH = DATA_DIR / "statistical_thresholds.json"
BASE_XLSX = Path(os.environ.get("DATASET_XLSX", BASE.parent / "ACT.xlsx"))
FRONTEND_DIST = BASE.parent / "frontend" / "dist"   # built SPA (single-service deploy)

DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Transponder AI — Predictive Maintenance Platform", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

STATE: dict = {"base": None, "base_stats": None, "active_id": "base",
               "analyses": {}, "meta": None}

TABLE_COLS = ["transponder_id", "segment_id", "segment_pos", "battery_voltage",
              "energy_mah", "events", "no_ack_events", "timing_packets",
              "resets", "retransmissions", "anomaly_score", "risk_score",
              "risk_level"]


def _add_diagnostics(df: pd.DataFrame) -> pd.DataFrame:
    """Génère la colonne diagnostics (hypothèses de maintenance) à partir
    des règles statistiques et des flags déjà calculés par ml.score."""
    thresholds = json.loads(THRESH_PATH.read_text()) if THRESH_PATH.exists() else {}
    out = df.copy()
    out["diagnostics"] = out.apply(
        lambda r: dg.diagnose_row(r, thresholds, lang="fr"), axis=1)
    return out

TRAIN_BANDS = {"q70": 55.0, "q85": 70.0, "q95": 85.0}   # fallback defaults


# ----------------------------------------------------------- state
def get_config() -> dict:
    saved = json.loads(CONFIG_PATH.read_text()) if CONFIG_PATH.exists() else {}
    cfg = {**saved.get("thresholds", saved)}
    if not CONFIG_PATH.exists():
        save_config(cfg)
    return cfg


def save_config(thresholds: dict):
    CONFIG_PATH.write_text(json.dumps(thresholds, indent=2))


def load_base():
    if STATE["base"] is None:
        if DATASET_PATH.exists():
            STATE["base"] = pd.read_pickle(DATASET_PATH)
            STATE["base_stats"] = json.loads(
                (DATA_DIR / "cleaning_stats.json").read_text())
            STATE["meta"] = json.loads(
                (DATA_DIR / "model_meta.json").read_text()) if \
                (DATA_DIR / "model_meta.json").exists() else None
        elif BASE_XLSX.exists():
            df, stats = load_excel(str(BASE_XLSX))
            df.to_pickle(DATASET_PATH)
            (DATA_DIR / "cleaning_stats.json").write_text(
                json.dumps(stats, indent=2, default=str))
            STATE["base"] = df
            STATE["base_stats"] = stats
        else:
            # No trained dataset and no source Excel: first public boot on a
            # deployment without the confidential ACT.xlsx. Fall back to a
            # clearly-labelled synthetic demonstration fleet.
            df, stats = demo_mod.generate()
            df.to_pickle(DATASET_PATH)
            (DATA_DIR / "cleaning_stats.json").write_text(
                json.dumps(stats, indent=2, default=str))
            STATE["base"] = df
            STATE["base_stats"] = stats
        rescore_all()
    return STATE["base"]


def rescore_all():
    """Re-apply model + current data-driven thresholds to base + analyses."""
    cfg = get_config()
    if not (MODELS_DIR / "model.joblib").exists():
        ml_mod.train(STATE["base"])                    # first-boot convenience
    m = joblib.load(ml_mod.MODEL_PATH)
    STATE["meta"] = m["meta"]
    (DATA_DIR / "model_meta.json").write_text(
        json.dumps(m["meta"], indent=2, default=str))
    bands = m["meta"].get("stability", {})
    global TRAIN_BANDS
    # --- remove previously scored columns to avoid duplicate columns on concat ---
    SCORE_COLS = ["anomaly_score", "risk_score", "risk_level",
                  "rule_flags", "active_rules", "feature_contribution",
                  "diagnostics"]
    base_clean = STATE["base"].drop(
        columns=[c for c in SCORE_COLS if c in STATE["base"].columns],
        errors="ignore")
    TRAIN_BANDS = {
        "q70": float(np.quantile(
            base_clean["risk_score"].dropna(), 0.70)
            if "risk_score" in base_clean.columns else 55.0),
        "q85": float(np.quantile(
            base_clean["risk_score"].dropna(), 0.85)
            if "risk_score" in base_clean.columns else 70.0),
        "q95": float(np.quantile(
            base_clean["risk_score"].dropna(), 0.95)
            if "risk_score" in base_clean.columns else 85.0),
    } if bands else {"q70": 55.0, "q85": 70.0, "q95": 85.0}
    scored_df, _ = ml_mod.score(base_clean)
    scored_df = _add_diagnostics(scored_df)
    STATE["base"] = pd.concat([base_clean.reset_index(drop=True),
                               scored_df.reset_index(drop=True)], axis=1)
    for aid, rec in STATE["analyses"].items():
        if rec.get("df") is not None:
            df_clean = rec["df"].drop(
                columns=[c for c in SCORE_COLS if c in rec["df"].columns],
                errors="ignore")
            sdf, _ = ml_mod.score(df_clean)
            sdf = _add_diagnostics(sdf)
            rec["df"] = pd.concat([df_clean.reset_index(drop=True),
                                   sdf.reset_index(drop=True)], axis=1)


def active() -> pd.DataFrame:
    load_base()
    if STATE["active_id"] != "base":
        rec = STATE["analyses"].get(STATE["active_id"])
        if rec and rec.get("df") is not None:
            return rec["df"]
    return STATE["base"]


def save_analysis(df: pd.DataFrame, name: str, stats: dict, source: str) -> str:
    aid = uuid.uuid4().hex[:12]
    SCORE_COLS = ["anomaly_score", "risk_score", "risk_level",
                  "rule_flags", "active_rules", "feature_contribution",
                  "diagnostics"]
    df_clean = df.drop(columns=[c for c in SCORE_COLS if c in df.columns], errors="ignore")
    scored_df, _ = ml_mod.score(df_clean)
    scored_df = _add_diagnostics(scored_df)
    df = pd.concat([df_clean.reset_index(drop=True),
                    scored_df.reset_index(drop=True)], axis=1)
    rec = {"df": df, "name": name, "stats": stats, "source": source,
           "created_at": dt.datetime.now().isoformat(timespec="seconds")}
    STATE["analyses"][aid] = rec
    meta = {k: v for k, v in rec.items() if k != "df"}
    (DATA_DIR / f"analysis_{aid}.json").write_text(
        json.dumps(meta, indent=2, default=str))
    df.to_pickle(DATA_DIR / f"analysis_{aid}.pkl")
    STATE["active_id"] = aid
    return aid


def restore_analyses():
    for f in DATA_DIR.glob("analysis_*.json"):
        aid = f.stem.replace("analysis_", "")
        if aid in STATE["analyses"]:
            continue
        rec = json.loads(f.read_text())
        dfp = DATA_DIR / f"analysis_{aid}.pkl"
        rec["df"] = pd.read_pickle(dfp) if dfp.exists() else None
        STATE["analyses"][aid] = rec
    STATE["analyses"] = dict(sorted(STATE["analyses"].items(),
                                    key=lambda kv: kv[1].get("created_at", ""),
                                    reverse=True))


@app.on_event("startup")
def startup():
    load_base()
    restore_analyses()


# ----------------------------------------------------------- helpers
def _py(obj):
    if isinstance(obj, dict):
        return {k: _py(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_py(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return None if np.isnan(obj) else float(obj)
    if isinstance(obj, float) and np.isnan(obj):
        return None
    return obj


def _clean_records(df: pd.DataFrame) -> list[dict]:
    return _py(df.replace({np.nan: None}).to_dict(orient="records"))


# ----------------------------------------------------------- health
@app.get("/api/health")
def health():
    return {"status": "ok",
            "model_trained": Path(ml_mod.MODEL_PATH).exists(),
            "active_dataset": STATE["active_id"],
            "devices": int(len(active()))}


# ----------------------------------------------------------- dashboard
@app.get("/api/dashboard")
def dashboard():
    df = active()
    counts = df["risk_level"].value_counts().to_dict()
    total = len(df)
    risk_weights = {"Critical": 1.0, "High Risk": .6, "Medium Risk": .3,
                    "Low Risk": .1, "Normal": 0}
    health = round(max(0.0, 100 - df["risk_level"].map(risk_weights).sum() / total * 100), 1)

    by_segment = (df.groupby("segment_id")
                  .agg(transponders=("transponder_id", "size"),
                       anomalies=("risk_level",
                                  lambda s: int(s.isin(["Medium Risk", "High Risk",
                                                       "Critical"]).sum())),
                       no_ack=("no_ack_events", "sum"),
                       retrans=("retransmissions", "sum"),
                       voltage=("battery_voltage", "mean"))
                  .sort_values("anomalies", ascending=False).reset_index())

    top10 = df.nlargest(10, "risk_score")[
        ["transponder_id", "segment_id", "risk_score", "risk_level"]]
    top_resets = df.nlargest(10, "resets")[
        ["transponder_id", "segment_id", "resets", "risk_level"]]

    type_counts: dict[str, int] = {}
    for flags in df.get("rule_flags", pd.Series([{}] * total)):
        for code, trig in (flags or {}).items():
            if trig:
                type_counts[code] = type_counts.get(code, 0) + 1

    dt_ = df[["registration_date", "risk_level"]].dropna(
        subset=["registration_date"]).copy()
    if len(dt_):
        dt_["month"] = dt_["registration_date"].dt.strftime("%Y-%m")
        timeline = (dt_.pivot_table(index="month", columns="risk_level",
                                    aggfunc="size", fill_value=0)
                    .reindex(columns=[l for l in dg.RISK_ORDER if l != "Normal"],
                             fill_value=0).reset_index())
    else:
        timeline = []

    thresholds = json.loads(THRESH_PATH.read_text()) if THRESH_PATH.exists() else {}

    return {
        "kpis": {
            "total": int(total),
            "normal": int(counts.get("Normal", 0) + counts.get("Low Risk", 0)),
            "suspects": int(counts.get("Low Risk", 0) + counts.get("Medium Risk", 0)),
            "anomalies": int(counts.get("Medium Risk", 0) + counts.get("High Risk", 0) +
                             counts.get("Critical", 0)),
            "critical": int(counts.get("Critical", 0)),
            "high_risk": int(counts.get("High Risk", 0) + counts.get("Critical", 0)),
            "total_resets": int(df["resets"].fillna(0).sum()),
            "anomaly_rate": round(
                100 * float(df["risk_level"].isin(["Medium Risk", "High Risk",
                                                    "Critical"]).sum()) / total, 1),
            "invalid": int((STATE["base_stats"] or {}).get("invalid_rows", 0)),
            "segments": int(df["segment_id"].nunique()),
            "health_score": health,
        },
        "risk_distribution": [{"level": l, "count": int(counts.get(l, 0))}
                              for l in dg.RISK_ORDER],
        "voltage_dist": _hist(df, "battery_voltage", 14),
        "energy_dist": _hist(df, "energy_mah", 12),
        "segments": _clean_records(by_segment),
        "top10": _clean_records(top10),
        "top_resets": _clean_records(top_resets),
        "anomaly_types": [{"type": k, "count": v} for k, v in type_counts.items()],
        "timeline": _clean_records(timeline) if isinstance(timeline, pd.DataFrame) else [],
        "thresholds": thresholds,
        "health_method": ("Health = 100 − (Σ pondération risque / effectif) × 100. "
                          "Pondérations: Critical 100 %, High 60 %, Medium 30 %, Low 10 %. "
                          "Seuils de risque: quartiles empiriques (q70/q85/q95) du score de risque "
                          "du parc d'entraînement. (EN: weighted fleet risk mix; transparent.)"),
    }


def _hist(df: pd.DataFrame, col: str, bins: int):
    s = pd.to_numeric(df[col], errors="coerce").dropna()
    if s.empty:
        return []
    counts, edges = np.histogram(s, bins=bins)
    return [{"bin": f"{edges[i]:.2f}–{edges[i+1]:.2f}", "count": int(c)}
            for i, c in enumerate(counts)]


# ----------------------------------------------------------- monitoring
@app.get("/api/search")
def search(q: str = ""):
    if len(q) < 1:
        return []
    df = active()
    hits = df[df["transponder_id"].astype(str).str.startswith(q) |
              df["segment_pos"].str.contains(q, case=False, na=False)]
    hits = hits.nlargest(8, "risk_score")
    return _clean_records(hits[["transponder_id", "segment_id", "segment_pos",
                                "risk_level", "risk_score"]])


@app.get("/api/compare")
def compare(ids: str):
    df = active()
    thresholds = json.loads(THRESH_PATH.read_text()) if THRESH_PATH.exists() else {}
    out = []
    for tid in [i.strip() for i in ids.split(",") if i.strip()][:6]:
        r = df[df["transponder_id"] == tid]
        if r.empty:
            continue
        r = r.iloc[0]
        out.append({"transponder_id": tid, "segment_id": str(r["segment_id"]),
                    "battery_voltage": None if pd.isna(r["battery_voltage"])
                    else float(r["battery_voltage"]),
                    "energy_mah": None if pd.isna(r["energy_mah"]) else float(r["energy_mah"]),
                    "events": int(r["events"]), "no_ack_events": int(r["no_ack_events"]),
                    "resets": int(r["resets"]), "retransmissions": int(r["retransmissions"]),
                    "risk_score": None if pd.isna(r["risk_score"]) else float(r["risk_score"]),
                    "risk_level": r["risk_level"],
                    "rule_flags": r.get("rule_flags", {}),
                    "active_rules": r.get("active_rules", []),
                    "diagnostics": dg.diagnose_row(r, thresholds, lang="fr")})
    if not out:
        raise HTTPException(404, "No transponder found for these ids")
    return _py(out)


@app.get("/api/segments")
def segments():
    return sorted(active()["segment_id"].astype(str).unique().tolist())


@app.get("/api/transponders")
def transponders(search: str = "", segment: str = "all", risk: str = "all",
                 sort: str = "risk_score", order: str = "desc",
                 page: int = 1, size: int = 25):
    df = active()
    if risk != "all":
        df = df[df["risk_level"] == risk]
    if segment != "all":
        df = df[df["segment_id"].astype(str) == segment]
    if search:
        df = df[df["transponder_id"].str.contains(search, case=False, na=False) |
                df["segment_pos"].str.contains(search, case=False, na=False)]
    col = {"risk_score": "risk_score", "anomaly_score": "risk_score",
           "battery_voltage": "battery_voltage", "energy_mah": "energy_mah",
           "events": "events", "resets": "resets"}.get(sort, "risk_score")
    df = df.sort_values(col, ascending=(order != "desc"), na_position="last")
    page_df = df.iloc[(page - 1) * size: page * size][TABLE_COLS]
    return {"total": int(len(df)), "page": page,
            "items": _clean_records(page_df)}


# ----------------------------------------------------------- detail
@app.get("/api/transponders/{tid}")
def transponder_detail(tid: str):
    df = active()
    rows = df[df["transponder_id"] == tid]
    if rows.empty:
        raise HTTPException(404, "Transponder not found")
    r = rows.iloc[0]
    similar = df[(df["segment_id"] == r["segment_id"]) &
                 (df["transponder_id"] != tid)]
    sample = (similar.sample(min(8, len(similar)), random_state=1)
              if len(similar) else df.head(0))
    thresholds = json.loads(THRESH_PATH.read_text()) if THRESH_PATH.exists() else {}
    diag = dg.diagnose_row(r, thresholds, lang="fr")
    return {
        "device": {k: (None if pd.isna(v) else str(v))
                   for k, v in {
                       "transponder_id": tid, "segment_id": r["segment_id"],
                       "segment_pos": r["segment_pos"],
                       "switch_state": r.get("switch_state"),
                       "registration_date": r.get("registration_date"),
                       "production_data": r.get("production_data"),
                       "product_revision": r.get("product_revision"),
                       "sheet": r.get("sheet")}.items()},
        "lifecycle": {"events": int(r["events"]) if pd.notna(r["events"]) else None,
                      "no_ack_events": int(r["no_ack_events"]) if pd.notna(r["no_ack_events"]) else None,
                      "timing_packets": int(r["timing_packets"]) if pd.notna(r["timing_packets"]) else None,
                      "resets": int(r["resets"]) if pd.notna(r["resets"]) else None,
                      "retransmissions": int(r["retransmissions"]) if pd.notna(r["retransmissions"]) else None,
                      "risk_score": None if pd.isna(r["risk_score"]) else float(r["risk_score"]),
                      "anomaly_score": None if pd.isna(r["anomaly_score"]) else float(r["anomaly_score"]),
                      "risk_level": r["risk_level"]},
        "rule_flags": r.get("rule_flags", {}),
        "active_rules": r.get("active_rules", []),
        "feature_contribution": r.get("feature_contribution", []),
        "diagnostics": diag,
        "similar": _clean_records(
            sample[["transponder_id", "segment_pos", "energy_mah", "battery_voltage",
                    "no_ack_events", "retransmissions", "risk_score"]]),
        "fleet": {"battery_median": float(df["battery_voltage"].median()),
                  "energy_median": float(df["energy_mah"].median()),
                  "no_ack_ratio_mean": float(
                      (df["no_ack_events"] / df["events"].replace(0, np.nan)).mean())},
        "thresholds": thresholds,
        "scientific_note": ("Score = 60 % Isolation Forest (multivarié) + 40 % règles "
                            "statistiques univariées (seuils: IQR fences / 95e percentile "
                            "d'ACT.xlsx). Anomalie statistique ≠ panne confirmée: aucun "
                            "label de défaillance n'existe dans le jeu de données."),
    }


# ----------------------------------------------------------- model
@app.get("/api/model/info")
def model_info():
    if not Path(ml_mod.MODEL_PATH).exists():
        return {"status": "not_trained"}
    meta = joblib.load(ml_mod.MODEL_PATH)["meta"]
    return {"status": "ready", **meta}


class TrainBody(BaseModel):
    contamination: float = 0.05


@app.post("/api/model/train")
def model_train(body: TrainBody = Body(default=TrainBody())):
    base_raw = pd.read_pickle(DATASET_PATH)
    meta = ml_mod.train(base_raw, contamination=body.contamination)
    rescore_all()
    return {"message": "Model retrained with data-driven thresholds. Fleet re-scored.",
            **meta}


@app.post("/api/model/evaluate")
def model_evaluate():
    base_raw = pd.read_pickle(DATASET_PATH)
    X, valid = ml_mod.build_matrix(base_raw)
    Xv = X[valid].fillna(0)
    m = joblib.load(ml_mod.MODEL_PATH)
    cont = float(m["meta"]["contamination"])
    kf = KFold(n_splits=min(5, max(2, len(Xv) // 200)), shuffle=True, random_state=42)
    from sklearn.ensemble import IsolationForest as IF
    rates, scores_ = [], []
    for tr, te in kf.split(Xv):
        sub = IF(n_estimators=200, contamination=cont, random_state=42).fit(Xv.iloc[tr])
        d = sub.decision_function(Xv.iloc[te])
        rates.append(float((d < 0).mean()))
        scores_.append(float(np.mean(d)))
    arr = np.array(rates)
    return {"method": ("K-Fold stability on IsolationForest decision scores. "
                       "No failure labels exist -> this measures score stability, "
                       "NOT failure-prediction accuracy."),
            "folds": int(arr.shape[0]),
            "mean_anomaly_rate_per_fold": float(arr.mean()),
            "anomaly_rate_std": float(arr.std()),
            "mean_decision_score": float(np.mean(scores_)),
            "score_std": float(np.std(scores_)),
            "contamination": cont,
            "interpretation": ("Low fold-to-fold standard deviation in anomaly rate "
                               "means the detector is stable on this fleet.")}


# ----------------------------------------------------------- recommendations
@app.get("/api/recommendations")
def recommendations(risk: str = "all", limit: int = 200):
    df = active()
    if risk != "all":
        df = df[df["risk_level"] == risk]
    df = df[(df["risk_level"] != "Normal") | ~df["active_rules"].apply(
        lambda x: len(x) == 0 if isinstance(x, list) else True)]
    df = df.sort_values(["risk_score", "anomaly_score"],
                        ascending=[False, False])
    thresholds = json.loads(THRESH_PATH.read_text()) if THRESH_PATH.exists() else {}
    out = []
    for _, r in df.head(limit).iterrows():
        diag = dg.diagnose_row(r, thresholds, lang="fr")
        out.append({
            "transponder_id": r["transponder_id"], "segment_id": str(r["segment_id"]),
            "segment_pos": str(r["segment_pos"]),
            "battery_voltage": None if pd.isna(r["battery_voltage"]) else float(r["battery_voltage"]),
            "energy_mah": None if pd.isna(r["energy_mah"]) else float(r["energy_mah"]),
            "risk_score": None if pd.isna(r["risk_score"]) else float(r["risk_score"]),
            "risk_level": r["risk_level"],
            "priority": {"Critical": 1, "High Risk": 2, "Medium Risk": 3,
                         "Low Risk": 4, "Normal": 5}.get(r["risk_level"], 5),
            "anomaly_types": r.get("active_rules", []),
            "diagnostic": diag[0]["diagnostic"] if diag else "",
            "solution": diag[0]["solution"] if diag else "",
        })
    return {"items": out, "total": int(len(df))}


# ----------------------------------------------------------- statistics (NEW)
@app.get("/api/statistics")
def statistics():
    """Full statistical justification of thresholds & model (data-driven, no arbitrary choice)."""
    df = load_base()
    thresholds = json.loads(THRESH_PATH.read_text()) if THRESH_PATH.exists() else {}
    meta = STATE["meta"] or {}
    univ = thresholds.get("univariate", {})
    return {
        "dataset": {
            "n_transponders": int(len(df)),
            "n_segments": int(df["segment_id"].nunique()),
            "n_invalid_rows": int((STATE["base_stats"] or {}).get("invalid_rows", 0)),
            "n_duplicates_removed": int((STATE["base_stats"] or {}).get("deduplicated", 0)),
            "registration_range": {
                "min": str(df["registration_date"].min()),
                "max": str(df["registration_date"].max()),
                "missing": int(df["registration_date"].isna().sum()),
            },
        },
        "univariate_statistics": univ,
        "thresholds": {k: v for k, v in thresholds.items() if k != "univariate"},
        "model": {
            "algorithm": "Isolation Forest (unsupervised, scikit-learn)",
            "n_features": len(ml_mod.FEATURES),
            "features": ml_mod.FEATURES,
            "contamination": float(meta.get("contamination", 0.05)),
            "stability": meta.get("stability", {}),
            "note": meta.get("note", ""),
        },
        "methodology": [
            "1. Seuils data-driven: chaque seuils provient de la distribution empirique d'ACT.xlsx "
            "(mediane, MAD, fences IQR Q1−1.5×IQR, percentiles 5/95). Aucun seuil arbitraire.",
            "2. Apprentissage non supervisé (Isolation Forest): pas d'etiquette de panne dans "
            "ACT.xlsx -> detection d'anomalie, pas de prediction de panne confirmee.",
            "3. Pas de fuite de donnees: scaler et modele entraine uniquement sur le train split ; "
            "l'evaluation utilise un hold-out + validation croisee K-Fold sur l'entrainement uniquement.",
            "4. Score de risque explicable: 60 % score multivarie Isolation Forest + 40 % règles "
            "statistiques univariees, chaque regle ponderee par son inverse de frequence (rarerule).",
            "5. Une anomalie statistique n'est pas une panne confirmee: tous les diagnostics sont "
            "des hypotheses a verifier.",
        ],
    }


# ----------------------------------------------------------- import/export/report/config
@app.post("/api/import")
def import_excel(file: UploadFile = File(...)):
    suffix = Path(file.filename or "upload.xlsx").suffix
    if suffix.lower() not in (".xlsx", ".xls"):
        raise HTTPException(400, "Expected an Excel file (.xlsx/.xls)")
    tmp = DATA_DIR / f"upload_{uuid.uuid4().hex[:8]}{suffix}"
    with open(tmp, "wb") as fh:
        fh.write(file.file.read())
    try:
        df, stats = load_excel(str(tmp))
    except ValueError as exc:
        tmp.unlink(missing_ok=True)
        raise HTTPException(400, f"Structure check failed: {exc}") from exc
    finally:
        tmp.unlink(missing_ok=True)
    scored_df, _ = ml_mod.score(df)
    df = pd.concat([df.reset_index(drop=True), scored_df.reset_index(drop=True)], axis=1)
    aid = save_analysis(df, file.filename or "import", stats, "upload")
    preview = df.head(25)[TABLE_COLS]
    return {"analysis_id": aid, "stats": _py(stats),
            "preview": _clean_records(preview),
            "risk_distribution": _py(df["risk_level"].value_counts().to_dict())}


@app.get("/api/analyses")
def analyses():
    restore_analyses()
    items = []
    for aid, rec in STATE["analyses"].items():
        items.append({"id": aid, "name": rec.get("name"), "source": rec.get("source"),
                      "created_at": rec.get("created_at"),
                      "stats": rec.get("stats"),
                      "has_data": rec.get("df") is not None,
                      "active": aid == STATE["active_id"]})
    items.append({"id": "base", "name": "ACT.xlsx (jeu de référence)",
                  "source": "base", "created_at": None, "stats": STATE["base_stats"],
                  "has_data": True, "active": STATE["active_id"] == "base"})
    return items


@app.post("/api/analyses/{aid}/activate")
def activate(aid: str):
    if aid == "base":
        STATE["active_id"] = "base"
        return {"active": aid}
    restore_analyses()
    if aid not in STATE["analyses"] or STATE["analyses"][aid].get("df") is None:
        raise HTTPException(404, "Analysis not found")
    STATE["active_id"] = aid
    return {"active": aid}


@app.get("/api/export")
def export(analysis_id: str = "active", fmt: str = "xlsx", ids: str = ""):
    df = active() if analysis_id == "active" else \
        (STATE["analyses"].get(analysis_id) or {}).get("df")
    if df is None:
        raise HTTPException(404, "Analysis not found")
    out = df.copy()
    if ids:
        wanted = {i.strip() for i in ids.split(",")}
        out = out[out["transponder_id"].isin(wanted)]
    thresholds = json.loads(THRESH_PATH.read_text()) if THRESH_PATH.exists() else {}
    diag_col, sol_col = [], []
    for _, r in out.iterrows():
        d = dg.diagnose_row(r, thresholds, lang="fr")
        diag_col.append(d[0]["diagnostic"] if d else "")
        sol_col.append(d[0]["solution"] if d else "")
    out["diagnostic"] = diag_col
    out["solution"] = sol_col
    keep = TABLE_COLS + ["diagnostic", "solution"]
    buf = io.BytesIO()
    name = "diagnostics.csv"
    if fmt == "xlsx":
        out[keep].to_excel(buf, index=False)
        name = "diagnostics.xlsx"
    else:
        out[keep].to_csv(buf, index=False)
        name = "diagnostics.csv"
    buf.seek(0)
    media = {"xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}.get(fmt, "text/csv")
    return StreamingResponse(buf, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/report/pdf")
def report_pdf(aid: str = "active", transponder: str | None = None):
    cfg = get_config()
    if transponder:
        df = active()
        rows = df[df["transponder_id"] == transponder]
        if rows.empty:
            raise HTTPException(404)
        buf = transponder_pdf(rows.iloc[0], cfg, active())
        name = f"transponder_{transponder}.pdf"
    else:
        df = active() if aid == "active" else (STATE["analyses"].get(aid) or {"df": None}).get("df")
        if df is None:
            raise HTTPException(404)
        buf = maintenance_pdf(df, cfg)
        name = "maintenance_report.pdf"
    return StreamingResponse(buf, media_type="application/pdf",
                             headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/api/config")
def read_config():
    return get_config()


@app.post("/api/config")
def write_config(body: dict):
    merged = {**body.get("thresholds", body)}
    save_config(merged)
    rescore_all()
    return {"message": "Configuration saved and datasets re-scored.",
            "thresholds": merged}


# ----------------------------------------------------------- operations research
@app.get("/api/optimize/constraints")
def optimize_constraints():
    return _py(opt_mod.get_constraints(active()))


@app.post("/api/optimize/schedule")
def optimize_schedule(body: dict | None = Body(default=None)):
    try:
        return _py(opt_mod.optimize(active(), body or {}))
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=400, detail=f"Optimization failed: {exc}")


# ----------------------------------------------------------- static SPA
# When the built frontend is present (single-service deployment), serve it from
# the same origin as the API so `GET /` returns the app and `/api/*` the data.
if FRONTEND_DIST.exists():
    _assets = FRONTEND_DIST / "assets"
    if _assets.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        root = FRONTEND_DIST.resolve()
        candidate = (root / full_path).resolve()
        if candidate.is_file() and root in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(root / "index.html")
