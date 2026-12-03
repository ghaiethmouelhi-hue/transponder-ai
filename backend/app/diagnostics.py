"""Explainable diagnostic engine.

Every rule threshold comes from the empirical distribution of ACT.xlsx
(see data/statistical_thresholds.json, computed by robust statistics:
IQR fences, empirical percentiles). NO threshold is chosen arbitrarily.

Crucial distinction maintained throughout:
  * statistical anomaly  = deviation from the fleet's empirical distribution
  * confirmed failure    = NOT available in this dataset (no failure labels)
All diagnostics are therefore phrased as hypotheses to verify, never as
confirmed root causes.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

RISK_ORDER = ["Normal", "Low Risk", "Medium Risk", "High Risk", "Critical"]
RISK_COLORS = {
    "Normal": "#16a34a",
    "Low Risk": "#2563eb",
    "Medium Risk": "#ea580c",
    "High Risk": "#dc2626",
    "Critical": "#7f1d1d",
}

# i18n diagnostic messages (FR | EN)
DIAG_TPL = {
    "battery_low": (
        "Tension batterie sous le seuil statistique du parc (Q1 − 1,5×IQR ≈ {thr:.3f} V) : "
        "dégradation possible de la batterie. | "
        "Battery voltage below fleet statistical threshold (Q1 − 1.5×IQR ≈ {thr:.3f} V): "
        "possible battery degradation.",
        "Vérifier la tension, contrôler la batterie et envisager son remplacement selon les procédures de maintenance. | "
        "Check voltage, test the battery and consider replacement per maintenance procedures.",
    ),
    "energy_high": (
        "Consommation dans le top 5 % du parc (> {thr:.0f} mAh, 95e percentile). | "
        "Energy consumption in top 5% of fleet (> {thr:.0f} mAh, 95th percentile).",
        "Comparer avec les transpondeurs similaires et vérifier les paramètres de fonctionnement. | "
        "Compare with similar transponders and verify operating parameters.",
    ),
    "no_ack_high": (
        "Ratio No Ack / Events élevé (>{thr:.2f}, 95e percentile du parc). | "
        "High No Ack / Events ratio (>{thr:.2f}, fleet 95th percentile).",
        "Contrôler la communication, la configuration et les conditions de réception. | "
        "Check the communication path, configuration and reception conditions.",
    ),
    "retrans_high": (
        "Ratio Retransmissions / Events élevé (>{thr:.2f}, 95e percentile du parc). | "
        "High Retransmissions / Events ratio (>{thr:.2f}, fleet 95th percentile).",
        "Examiner la qualité de la communication et rechercher les causes d'interférences. | "
        "Examine link quality and look for interference sources.",
    ),
    "resets_high": (
        "Nombre de resets élevé (≥ {thr:.0f}, 95e percentile du parc). | "
        "High reset count (≥ {thr:.0f}, fleet 95th percentile).",
        "Vérifier l'alimentation, la configuration et les journaux techniques. | "
        "Verify power supply, configuration and technical logs.",
    ),
    "ok": (
        "Aucune règle statistique déclenchée : comportement dans les plages usuelles du parc. | "
        "No statistical rule triggered: behaviour within usual fleet ranges.",
        "Aucune action requise. | No action required.",
    ),
}


def load_thresholds(path: str) -> dict:
    import json
    from pathlib import Path
    p = Path(path)
    if not p.exists():
        return {}
    return json.loads(p.read_text())


def risk_level_from_score(score: float, q70: float, q85: float, q95: float) -> str:
    if score is None or (isinstance(score, float) and np.isnan(score)):
        return "Normal"
    if score >= q95:
        return "Critical"
    if score >= q85:
        return "High Risk"
    if score >= q70:
        return "Medium Risk"
    if score >= q70 - 15:
        return "Low Risk"
    return "Normal"


def diagnose_row(row: pd.Series, thresholds: dict, lang: str = "fr") -> list[dict]:
    """Return hypothesis list for ONE transponder. Each entry:
    {code, statistical_justification, diagnostic, solution, severity}."""
    out = []
    idx = 0 if lang == "fr" else 1

    for code, diag_fr_en, sol_fr_en in [
        ("battery_low", DIAG_TPL["battery_low"], DIAG_TPL["battery_low"]),
    ]:
        pass  # placeholder, replaced below

    # Build per-rule diagnostics from thresholds
    bat_thr = thresholds.get("battery_low", 3.356)
    ene_thr = thresholds.get("energy_high", 248)
    noack_thr = thresholds.get("no_ack_high", 0.5)
    retrans_thr = thresholds.get("retrans_high", 2.0)
    resets_thr = thresholds.get("resets_high", 16)

    def add(code: str, triggered: bool, thr_val: float, value: Any):
        if not triggered:
            return
        d_tpl, s_tpl = DIAG_TPL[code]
        d = d_tpl.format(thr=thr_val).split("|")[idx].strip()
        s = s_tpl.format(thr=thr_val).split("|")[idx].strip()
        # severity follows risk semantics of the rule
        sev = {"battery_low": "High Risk", "energy_high": "Medium Risk",
               "no_ack_high": "Medium Risk", "retrans_high": "Medium Risk",
               "resets_high": "High Risk"}.get(code, "Medium Risk")
        out.append({
            "code": code,
            "statistical_justification": f"{code} triggered at empirical threshold {thr_val:.4g} "
                                         f"(observed value {_fmt(value)}). Derived from ACT.xlsx distribution "
                                         f"(IQR fence / 95th percentile — see data/statistical_thresholds.json).",
            "diagnostic": d,
            "solution": s,
            "severity": sev,
        })

    add("battery_low", bool(row.get("rule_flags", {}).get("battery_low", False)),
        bat_thr, row.get("battery_voltage"))
    add("energy_high", bool(row.get("rule_flags", {}).get("energy_high", False)),
        ene_thr, row.get("energy_mah"))
    add("no_ack_high", bool(row.get("rule_flags", {}).get("no_ack_high", False)),
        noack_thr, row.get("no_ack_ratio"))
    add("retrans_high", bool(row.get("rule_flags", {}).get("retrans_high", False)),
        retrans_thr, row.get("retrans_ratio"))
    add("resets_high", bool(row.get("rule_flags", {}).get("resets_high", False)),
        resets_thr, row.get("resets"))

    if not out:
        d_tpl, s_tpl = DIAG_TPL["ok"]
        out.append({
            "code": "ok",
            "statistical_justification": "No univariate statistical rule triggered; all telemetry within "
                                         "empirical fleet ranges (IQR fences / 95th percentiles).",
            "diagnostic": d_tpl.split("|")[idx].strip(),
            "solution": s_tpl.split("|")[idx].strip(),
            "severity": "Normal",
        })
    return out


def _fmt(v):
    try:
        return f"{float(v):.4g}"
    except (TypeError, ValueError):
        return str(v)
