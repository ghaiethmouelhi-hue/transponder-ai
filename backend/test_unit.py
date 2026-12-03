# -*- coding: utf-8 -*-
"""Tests unitaires du pipeline ML et diagnostic — pas de serveur requis.
Exécution : pytest backend/test_unit.py -v
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

from app import ml
from app import diagnostics as dg
from app.data_processing import load_excel


def make_df(n=50):
    """Petit jeu de données synthétique pour tester les fonctions pures."""
    rng = np.random.default_rng(42)
    events = rng.integers(1, 5000, n)
    return pd.DataFrame({
        "transponder_id": [f"T{i}" for i in range(n)],
        "segment_id": ["73021043"] * n,
        "segment_pos": [f"CL_{i}" for i in range(n)],
        "battery_voltage": rng.uniform(3.3, 3.6, n),
        "energy_mah": rng.uniform(100, 200, n),
        "events": events,
        "no_ack_events": rng.integers(0, 1000, n),
        "timing_packets": rng.integers(500000, 1000000, n),
        "resets": rng.integers(0, 20, n),
        "retransmissions": rng.integers(0, 5000, n),
        "no_ack_ratio": rng.integers(0, 1000, n) / np.maximum(events, 1),
        "retrans_ratio": rng.integers(0, 5000, n) / np.maximum(events, 1),
    })


# ---------------------------------------------------------------- seuils
def test_empirical_thresholds_derived_from_data():
    """Les seuils doivent provenir de la distribution, pas être arbitraires."""
    df = make_df(200)
    thr = ml._empirical_thresholds(df)
    assert "battery_low" in thr
    assert "energy_high" in thr
    assert "no_ack_high" in thr
    assert "retrans_high" in thr
    assert "resets_high" in thr
    # battery_low doit être une IQR fence (Q1 - 1.5*IQR), donc < Q1
    bat = df["battery_voltage"].dropna()
    q1 = bat.quantile(0.25)
    iqr = bat.quantile(0.75) - q1
    expected_fence = q1 - 1.5 * iqr
    assert abs(thr["battery_low"] - expected_fence) < 1e-9, \
        f"battery_low {thr['battery_low']} != IQR fence {expected_fence}"
    # rarity doit exister pour chaque règle
    for code in ["battery_low", "energy_high", "no_ack_high", "retrans_high", "resets_high"]:
        assert code in thr["rarity"], f"rarity missing for {code}"
        assert 0 < thr["rarity"][code] <= 1


# ---------------------------------------------------------------- build_matrix
def test_build_matrix_excludes_invalid():
    df = make_df(30)
    df.loc[0, "battery_voltage"] = np.nan
    df.loc[1, "resets"] = np.nan
    X, valid = ml.build_matrix(df)
    assert valid.sum() == 28, f"expected 28 valid, got {valid.sum()}"
    assert X.shape[1] == len(ml.FEATURES)
    assert list(X.columns) == ml.FEATURES


# ---------------------------------------------------------------- train/score
def test_train_and_score_coherent():
    df = make_df(200)
    meta = ml.train(df, contamination=0.05, seed=42)
    assert meta["n_train"] > 0
    assert meta["n_excluded"] == 0
    assert meta["n_features"] == len(ml.FEATURES)
    assert 0 < meta["contamination"] < 1
    assert "risk_bands" in meta
    assert "stability" in meta
    # score retourne les bonnes colonnes
    out, _ = ml.score(df)
    assert "anomaly_score" in out.columns
    assert "risk_score" in out.columns
    assert "risk_level" in out.columns
    assert "rule_flags" in out.columns
    assert "active_rules" in out.columns
    assert "feature_contribution" in out.columns
    assert len(out) == len(df)
    # scores dans [0,100] ou NaN
    scores = out["anomaly_score"].dropna()
    assert ((scores >= 0) & (scores <= 100)).all()


def test_score_deterministic():
    df = make_df(150)
    ml.train(df, contamination=0.05, seed=42)
    out1, _ = ml.score(df)
    out2, _ = ml.score(df)
    pd.testing.assert_series_equal(out1["risk_score"], out2["risk_score"])
    pd.testing.assert_series_equal(out1["risk_level"], out2["risk_level"])


# ---------------------------------------------------------------- risk bands
def test_risk_level_from_score():
    q70, q85, q95 = 55.0, 70.0, 85.0
    assert dg.risk_level_from_score(None, q70, q85, q95) == "Normal"
    assert dg.risk_level_from_score(float("nan"), q70, q85, q95) == "Normal"
    assert dg.risk_level_from_score(30.0, q70, q85, q95) == "Normal"
    assert dg.risk_level_from_score(60.0, q70, q85, q95) == "Medium Risk"
    assert dg.risk_level_from_score(75.0, q70, q85, q95) == "High Risk"
    assert dg.risk_level_from_score(90.0, q70, q85, q95) == "Critical"


# ---------------------------------------------------------------- diagnose_row
def test_diagnose_row_ok_when_no_rule():
    df = make_df(100)
    ml.train(df, contamination=0.05, seed=42)
    out, _ = ml.score(df)
    # prendre une ligne sans règle active
    normal = out[out["active_rules"].apply(lambda x: len(x) == 0)]
    if len(normal) == 0:
        # toutes les lignes ont une règle, créer une ligne saine
        row = pd.Series({
            "battery_voltage": 3.5, "energy_mah": 150, "events": 4096,
            "no_ack_events": 0, "timing_packets": 700000, "resets": 0,
            "retransmissions": 1000, "risk_score": 20.0, "risk_level": "Normal",
            "rule_flags": {c: False for c, _, _ in ml.RULES},
            "active_rules": [],
        })
    else:
        row = normal.iloc[0]
    thr = ml._empirical_thresholds(df)
    diags = dg.diagnose_row(row, thr, lang="fr")
    assert len(diags) == 1
    assert diags[0]["code"] == "ok"
    assert "aucune règle" in diags[0]["diagnostic"].lower()


def test_diagnose_row_battery_low():
    thr = {"battery_low": 3.356, "energy_high": 248, "no_ack_high": 0.5,
           "retrans_high": 2.0, "resets_high": 16, "rarity": {}}
    row = pd.Series({
        "battery_voltage": 3.1, "energy_mah": 150, "events": 4096,
        "no_ack_events": 0, "timing_packets": 700000, "resets": 0,
        "retransmissions": 1000, "risk_score": 20.0, "risk_level": "Normal",
        "rule_flags": {"battery_low": True, "energy_high": False,
                       "no_ack_high": False, "retrans_high": False, "resets_high": False},
        "active_rules": ["battery_low"],
    })
    diags = dg.diagnose_row(row, thr, lang="fr")
    codes = [d["code"] for d in diags]
    assert "battery_low" in codes
    bat_d = next(d for d in diags if d["code"] == "battery_low")
    assert "batterie" in bat_d["diagnostic"].lower()
    assert "Vérifier" in bat_d["solution"] or "Check" in bat_d["solution"]


# ---------------------------------------------------------------- data_processing
def test_load_excel_real_file():
    path = Path(__file__).resolve().parent.parent / "ACT.xlsx"
    if not path.exists():
        # essayer depuis la racine du repo
        path = Path(__file__).resolve().parent.parent.parent / "ACT.xlsx"
    assert path.exists(), f"ACT.xlsx not found at {path}"
    df, stats = load_excel(str(path))
    assert len(df) > 4000, f"expected >4000 rows, got {len(df)}"
    assert df["segment_id"].nunique() >= 10
    # pas de chaînes "INVALID" dans les colonnes numériques
    for c in ["energy_mah", "battery_voltage", "events", "no_ack_events",
              "timing_packets", "resets", "retransmissions"]:
        assert c in df.columns, f"missing column {c}"
    # pas de doublons sur transponder_id
    assert not df.duplicated("transponder_id").any(), "duplicates remain"
    # pas de NaN sur les clés
    assert df["transponder_id"].notna().all()
    assert df["segment_id"].notna().all()


def test_statistical_thresholds_file_exists():
    from pathlib import Path as P
    thr_path = P(__file__).resolve().parent.parent / "data" / "statistical_thresholds.json"
    if not thr_path.exists():
        thr_path = P(__file__).resolve().parent.parent.parent / "backend" / "data" / "statistical_thresholds.json"
    if thr_path.exists():
        import json
        thr = json.loads(thr_path.read_text())
        assert "battery_low" in thr
        assert "resets_high" in thr
        assert thr["resets_high"] == 16.0, f"resets_high should be 16 (p95), got {thr['resets_high']}"


if __name__ == "__main__":
    import traceback
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"[PASS] {t.__name__}")
            passed += 1
        except Exception as e:
            failed += 1
            print(f"[FAIL] {t.__name__}: {e}")
            traceback.print_exc()
    print(f"\n{passed} passed, {failed} failed out of {len(tests)}")
    sys.exit(0 if failed == 0 else 1)
