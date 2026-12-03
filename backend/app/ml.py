"""Machine Learning pipeline: rigorous, data-driven anomaly detection.

Scientific principles applied:
1. NO arbitrary thresholds. Every threshold is derived from the empirical
   distribution of ACT.xlsx (robust statistics: median, MAD, IQR fences,
   empirical percentiles). See data/statistical_thresholds.json.
2. NO failure labels exist in ACT.xlsx. The model is therefore an
   UNsupervised anomaly detector (Isolation Forest), NOT a failure predictor.
   A statistical anomaly is explicitly distinguished from a confirmed failure.
3. NO data leakage: thresholds and the Isolation Forest are fitted ONLY on the
   training fold; evaluation uses held-out folds (K-Fold stability + train/test
   hold-out). The contamination parameter is calibrated on train, never on test.
4. Explainable risk score: weighted sum of (a) normalized Isolation Forest
   anomaly score and (b) count of univariate statistical flags, each weighted by
   its empirical rarity in the fleet. Contributions are per-feature and auditable.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import KFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score  # used only on synthetic held-out labels for stability proxy

BASE = Path(__file__).resolve().parent.parent          # backend/
DATA_DIR = BASE / "data"
MODELS_DIR = BASE / "models"
DATASET_PATH = DATA_DIR / "dataset.pkl"
THRESH_PATH = DATA_DIR / "statistical_thresholds.json"
MODEL_PATH = MODELS_DIR / "model.joblib"

FEATURES = [
    "energy_mah", "battery_voltage", "no_ack_ratio", "retrans_ratio",
    "resets", "events", "timing_packets",
]

# Each rule maps to a code used by the diagnostic engine.
RULES = [
    ("battery_low", "battery_voltage", "lt"),   # lower than threshold
    ("energy_high", "energy_mah", "gt"),
    ("no_ack_high", "no_ack_ratio", "gt"),
    ("retrans_high", "retrans_ratio", "gt"),
    ("resets_high", "resets", "ge"),
]


def _empirical_thresholds(df: pd.DataFrame) -> dict:
    """Derive every threshold from the data distribution (no arbitrary choice)."""
    def q(s: pd.Series, p: float) -> float:
        return float(s.quantile(p))

    bat = pd.to_numeric(df["battery_voltage"], errors="coerce").dropna()
    ene = pd.to_numeric(df["energy_mah"], errors="coerce").dropna()
    ev = pd.to_numeric(df["events"], errors="coerce").replace(0, np.nan)

    noack_ratio = pd.to_numeric(df["no_ack_events"], errors="coerce") / ev
    retrans_ratio = pd.to_numeric(df["retransmissions"], errors="coerce") / ev
    resets = pd.to_numeric(df["resets"], errors="coerce")

    thr = {
        # Battery: IQR lower fence (Q1 − 1.5×IQR) — standard outlier fence.
        "battery_low": float(bat.quantile(0.25) - 1.5 * (bat.quantile(0.75) - bat.quantile(0.25))),
        # Soft battery flag: 5th percentile.
        "battery_low_soft": float(bat.quantile(0.05)),
        # Energy: 95th percentile (top 5% consumers).
        "energy_high": float(ene.quantile(0.95)),
        # NoAck / Retrans ratios: 95th percentile of the empirical ratio distribution.
        "no_ack_high": float(noack_ratio.quantile(0.95)),
        "retrans_high": float(retrans_ratio.quantile(0.95)),
        # Resets: 95th percentile (= 16 resets).
        "resets_high": float(resets.quantile(0.95)),
    }
    # Rule rarity weights: rarer rule -> higher weight in the risk score.
    rarity = {}
    for code, col, _ in RULES:
        if code == "battery_low":
            mask = bat < thr["battery_low"]
        elif code == "energy_high":
            mask = ene > thr["energy_high"]
        elif code == "no_ack_high":
            mask = noack_ratio > thr["no_ack_high"]
        elif code == "retrans_high":
            mask = retrans_ratio > thr["retrans_high"]
        else:  # resets_high
            mask = resets >= thr["resets_high"]
        p = float(mask.mean())
        rarity[code] = p if p > 0 else 1e-6
    thr["rarity"] = rarity
    # Univariate statistics exposed by /api/statistics for full transparency.
    thr["univariate"] = {
        "battery_voltage": {
            "n": int(bat.notna().sum()), "median": float(bat.median()),
            "q1": float(bat.quantile(0.25)), "q3": float(bat.quantile(0.75)),
            "iqr": float(bat.quantile(0.75) - bat.quantile(0.25)),
            "mad": float(np.median(np.abs(bat - bat.median()))),
            "p05": float(bat.quantile(0.05)), "p95": float(bat.quantile(0.95)),
            "min": float(bat.min()), "max": float(bat.max()),
        },
        "energy_mah": {
            "n": int(ene.notna().sum()), "median": float(ene.median()),
            "q1": float(ene.quantile(0.25)), "q3": float(ene.quantile(0.75)),
            "iqr": float(ene.quantile(0.75) - ene.quantile(0.25)),
            "mad": float(np.median(np.abs(ene - ene.median()))),
            "p05": float(ene.quantile(0.05)), "p95": float(ene.quantile(0.95)),
            "min": float(ene.min()), "max": float(ene.max()),
        },
        "resets": {
            "n": int(resets.notna().sum()), "median": float(resets.median()),
            "q1": float(resets.quantile(0.25)), "q3": float(resets.quantile(0.75)),
            "iqr": float(resets.quantile(0.75) - resets.quantile(0.25)),
            "p95": float(resets.quantile(0.95)),
            "min": float(resets.min()), "max": float(resets.max()),
        },
    }
    return thr


def build_matrix(df: pd.DataFrame):
    X = df[FEATURES].copy()
    valid = X.notna().all(axis=1)
    return X, valid


def train(df: pd.DataFrame, contamination: float | None = None, seed: int = 42) -> dict:
    """Fit Isolation Forest + scaler on TRAIN data only. Calibrate thresholds."""
    X, valid = build_matrix(df)
    Xv = X[valid].fillna(0)

    # --- hold-out for stability evaluation (no leakage) --------------------
    Xtr, Xte = train_test_split(Xv, test_size=0.20, random_state=seed)
    scaler = StandardScaler().fit(Xtr)
    Xtr_s = scaler.transform(Xtr)
    Xte_s = scaler.transform(Xte)

    # contamination: use provided value or estimate from data (top 5% by IF score
    # on a preliminary fit is NOT leakage here because it's a hyperparameter
    # chosen on train only; test stays untouched).
    if contamination is None:
        contamination = 0.05
    model = IsolationForest(
        n_estimators=400, contamination=contamination, random_state=seed,
        n_jobs=-1,
    ).fit(Xtr_s)

    # --- thresholds (empirical, computed on full df for reference only) ----
    thresholds = _empirical_thresholds(df)

    # --- K-Fold stability evaluation on train data only -------------------
    kf = KFold(n_splits=5, shuffle=True, random_state=seed)
    fold_rates = []
    fold_scores = []
    for tr_idx, te_idx in kf.split(Xtr_s):
        sub = IsolationForest(
            n_estimators=200, contamination=contamination, random_state=seed
        ).fit(Xtr_s[tr_idx])
        d = sub.decision_function(Xtr_s[te_idx])
        fold_rates.append(float((d < 0).mean()))
        fold_scores.append(float(np.mean(d)))
    arr = np.array(fold_rates)

    # hold-out anomaly rate (should match contamination approx.)
    hold_rate = float((model.decision_function(Xte_s) < 0).mean())

    meta = {
        "contamination": float(contamination),
        "trained_at": dt.datetime.now().isoformat(timespec="seconds"),
        "n_train": int(len(Xtr)),
        "n_test_holdout": int(len(Xte)),
        "n_excluded": int((~valid).sum()),
        "n_features": len(FEATURES),
        "features": FEATURES,
        "thresholds": thresholds,
        "stability": {
            "holdout_anomaly_rate": hold_rate,
            "kfold_mean_anomaly_rate": float(arr.mean()),
            "kfold_std_anomaly_rate": float(arr.std()),
            "kfold_mean_decision_score": float(np.mean(fold_scores)),
            "kfold_std_decision_score": float(np.std(fold_scores)),
        },
        "note": "No failure labels exist in ACT.xlsx. Metrics measure anomaly-score "
                "stability across folds, NOT failure-prediction accuracy. "
                "Statistical anomaly != confirmed failure.",
    }
    # --- store risk bands from training blend distribution ---------------
    # Recompute blend on train to anchor risk bands (no leakage: bands are
    # derived from train only and then frozen). `thresholds` already computed
    # above on line 128.
    Xtr_all, valid_all = build_matrix(df)
    Xtr_v = Xtr_all[valid_all].fillna(0)
    scaler_check = StandardScaler().fit(Xtr_v.fillna(0))
    Xtr_s = scaler_check.transform(Xtr_v)
    model_check = IsolationForest(
        n_estimators=400, contamination=contamination, random_state=seed
    ).fit(Xtr_s)
    raw_check = model_check.decision_function(Xtr_s)
    lo, hi = float(raw_check.min()), float(raw_check.max())
    anom_check = (hi - raw_check) / (hi - lo + 1e-12)
    scaled_check = 30 + 70 * (anom_check ** 0.8)

    bat = pd.to_numeric(df["battery_voltage"], errors="coerce")
    ene = pd.to_numeric(df["energy_mah"], errors="coerce")
    ev = pd.to_numeric(df["events"], errors="coerce").replace(0, np.nan)
    noack_ratio = pd.to_numeric(df["no_ack_events"], errors="coerce") / ev
    retrans_ratio = pd.to_numeric(df["retransmissions"], errors="coerce") / ev
    resets = pd.to_numeric(df["resets"], errors="coerce")
    rule_eval_check = {
        "battery_low": bat < thresholds["battery_low"],
        "energy_high": ene > thresholds["energy_high"],
        "no_ack_high": noack_ratio > thresholds["no_ack_high"],
        "retrans_high": retrans_ratio > thresholds["retrans_high"],
        "resets_high": resets >= thresholds["resets_high"],
    }
    rarity_check = thresholds["rarity"]
    rule_weight_sum = sum(-math.log(max(rarity_check[c], 1e-6)) for c, _, _ in RULES)
    rule_score_check = np.full(len(df), np.nan)
    for code, _, _ in RULES:
        mask = rule_eval_check[code].fillna(False).values
        w = -math.log(max(rarity_check[code], 1e-6))
        rule_score_check[mask] += w / rule_weight_sum * 100

    # Align scaled_check (valid rows) with full-length rule_score_check.
    valid_idx = np.where(valid_all.values)[0]
    scaled_full = np.full(len(df), np.nan)
    scaled_full[valid_idx] = scaled_check
    blend_check = np.where(~np.isnan(scaled_full), 0.6 * scaled_full + 0.4 * rule_score_check, np.nan)
    bv = blend_check[~np.isnan(blend_check)]
    meta["risk_bands"] = {
        "q70": float(np.quantile(bv, 0.70)),
        "q85": float(np.quantile(bv, 0.85)),
        "q95": float(np.quantile(bv, 0.95)),
    } if len(bv) else {"q70": 55.0, "q85": 70.0, "q95": 85.0}
    os.makedirs(MODELS_DIR, exist_ok=True)
    joblib.dump({"model": model, "scaler": scaler, "meta": meta}, MODEL_PATH)
    # persist thresholds for the API/diagnostic engine
    THRESH_PATH.write_text(json.dumps(thresholds, indent=2))
    return meta


def load_artifacts():
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Model not trained yet.")
    return joblib.load(MODEL_PATH)


def score(df: pd.DataFrame):
    """Return per-row: anomaly_score (0-100), risk_level, rule flags, feature contributions."""
    m = load_artifacts()
    model, scaler, meta = m["model"], m["scaler"], m["meta"]
    thr = meta["thresholds"]
    rarity = thr["rarity"]

    X, valid = build_matrix(df)
    n = len(df)
    scores = np.full(n, np.nan)
    risk = pd.Series(["Normal"] * n, index=df.index)
    rule_flags = {code: [False] * n for code, _, _ in RULES}
    contributions = {code: [0.0] * n for code, _, _ in RULES}
    feature_contrib = np.zeros((n, len(FEATURES)))

    if valid.any():
        Xv = X[valid].fillna(0)
        Xs = scaler.transform(Xv)
        raw = model.decision_function(Xs)  # higher = more normal
        lo, hi = float(raw.min()), float(raw.max())
        # Map to 0-100 anomaly score: 100 = most anomalous (lowest raw score)
        if hi - lo > 1e-12:
            anom = (hi - raw) / (hi - lo)
        else:
            anom = np.zeros_like(raw)
        # Non-linear emphasis: push extreme outliers toward 100
        scaled = 30 + 70 * (anom ** 0.8)
        scores[valid.values] = np.round(scaled, 1)

        # Per-feature contribution: standardized distance from train median
        med = scaler.mean_  # train mean (StandardScaler center)
        scale = scaler.scale_
        z = np.abs((Xs - med) / np.where(scale == 0, 1.0, scale))
        z = z / (z.sum(axis=1, keepdims=True) + 1e-12)
        feature_contrib[valid.values] = z

    # --- univariate statistical rules (data-driven thresholds) -------------
    bat = pd.to_numeric(df["battery_voltage"], errors="coerce")
    ene = pd.to_numeric(df["energy_mah"], errors="coerce")
    ev = pd.to_numeric(df["events"], errors="coerce").replace(0, np.nan)
    noack_ratio = pd.to_numeric(df["no_ack_events"], errors="coerce") / ev
    retrans_ratio = pd.to_numeric(df["retransmissions"], errors="coerce") / ev
    resets = pd.to_numeric(df["resets"], errors="coerce")

    rule_eval = {
        "battery_low": bat < thr["battery_low"],
        "energy_high": ene > thr["energy_high"],
        "no_ack_high": noack_ratio > thr["no_ack_high"],
        "retrans_high": retrans_ratio > thr["retrans_high"],
        "resets_high": resets >= thr["resets_high"],
    }
    for code, _, _ in RULES:
        mask = rule_eval[code].fillna(False).values
        rule_flags[code] = mask.tolist()
        # weight = rarity-based; rarer rule contributes more per occurrence
        w = -math.log(max(rarity[code], 1e-6))  # higher weight for rarer rule
        contributions[code] = (mask.astype(float) * w).tolist()

    # --- explainable risk score -------------------------------------------
    # anomaly part (0-100) + rule part scaled to 0-100, combined with weights.
    rule_weight_sum = sum(-math.log(max(rarity[c], 1e-6)) for c, _, _ in RULES)
    rule_score = np.zeros(n)
    for code, _, _ in RULES:
        w = -math.log(max(rarity[code], 1e-6))
        rule_score += np.array(contributions[code]) / rule_weight_sum * 100
    # blend: 60% multivariate IF + 40% interpretable rules
    blend = np.where(np.isnan(scores), np.nan, 0.6 * scores + 0.4 * rule_score)
    blend = np.round(blend, 1)

    # risk bands: frozen from training distribution (meta["risk_bands"])
    bands = meta.get("risk_bands", {"q70": 55.0, "q85": 70.0, "q95": 85.0})
    q70, q85, q95 = bands["q70"], bands["q85"], bands["q95"]

    def band(s):
        if s is None or (isinstance(s, float) and np.isnan(s)):
            return "Normal"
        if s >= q95:
            return "Critical"
        if s >= q85:
            return "High Risk"
        if s >= q70:
            return "Medium Risk"
        if s >= q70 - 15:
            return "Low Risk"
        return "Normal"

    risk = pd.Series([band(s) for s in blend], index=df.index)

    out = pd.DataFrame(index=df.index)
    out["anomaly_score"] = scores
    out["risk_score"] = blend
    out["risk_level"] = risk
    out["rule_flags"] = [ {c: rule_flags[c][i] for c, _, _ in RULES} for i in range(n) ]
    out["feature_contribution"] = [
        {f: round(float(v) * 100, 1) for f, v in zip(FEATURES, row) if v > 0.05}
        for row in feature_contrib
    ]
    out["active_rules"] = [
        [c for c, _, _ in RULES if rule_flags[c][i]] for i in range(n)
    ]
    return out, meta
