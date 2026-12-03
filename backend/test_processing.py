# -*- coding: utf-8 -*-
"""Self-check of data cleaning + ML pipeline (run: python test_processing.py)."""
import json
from pathlib import Path

from app.data_processing import load_excel
from app import ml, diagnostics as dg

assert Path("../ACT.xlsx").exists()

df, stats = load_excel("../ACT.xlsx")
print("stats:", stats)

# core structure
assert len(df) > 4000, "unexpectedly few rows"
for col in ["transponder_id", "segment_id", "battery_voltage", "energy_mah",
            "events", "no_ack_events", "retransmissions", "resets"]:
    assert col in df.columns, f"missing column {col}"

# no INVALID strings survive cleaning
assert not df[col].astype(str).str.contains("INVALID").any()

# numeric sanity
assert df["battery_voltage"].dropna().between(1.2, 4.2).all()
assert (df["retransmissions"].dropna() >= 0).all()

# no duplicate transponders
assert not df.duplicated("transponder_id").any()

# ML pipeline on the cleaned data
assert ml.train(df)["anomaly_rate"] > 0.01
scores, contrib, meta = ml.score(df)
assert scores.shape == (len(df),)

# risk levels on a synthetic sample
s = __import__("pandas").Series([0.0, 60.0, 75.0, 90.0])
levels = dg.risk_level(s, dg.DEFAULT_THRESHOLDS)
assert list(levels[:2]) == ["Normal", "Medium Risk"]
assert levels.iloc[3] == "Critical"

# diagnostics engine: low battery must trigger a battery hypothesis
row = {"battery_voltage": 3.1, "energy_mah": 400, "no_ack_ratio": 0.9,
       "retrans_ratio": 3.0, "resets": 32}
codes = [d["code"] for d in dg.diagnose(row, dg.DEFAULT_THRESHOLDS, {"energy_median": 152})]
assert "battery" in codes and "no_ack" in codes and "resets" in codes

print("ALL SELF-CHECKS PASSED")
