# -*- coding: utf-8 -*-
"""Statistical analysis of ACT.xlsx to derive DATA-DRIVEN thresholds (no arbitrary choices)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from app.data_processing import load_excel

df, stats = load_excel("../ACT.xlsx")
df = df.reset_index(drop=True)

NUM = ["battery_voltage", "energy_mah", "events", "no_ack_events",
       "timing_packets", "resets", "retransmissions"]
for c in NUM:
    df[c] = pd.to_numeric(df[c], errors="coerce")

# ---- 1) Univariate robust thresholds per variable -----------------------
def robust_stats(s: pd.Series):
    s = s.dropna()
    med = s.median()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    mad = np.median(np.abs(s - med))
    return {
        "n": int(len(s)), "min": float(s.min()), "max": float(s.max()),
        "mean": float(s.mean()), "median": float(med), "std": float(s.std()),
        "q1": float(q1), "q3": float(q3), "iqr": float(iqr), "mad": float(mad),
        "p05": float(s.quantile(0.05)), "p95": float(s.quantile(0.95)),
        "p99": float(s.quantile(0.99)), "p999": float(s.quantile(0.999)),
        "lower_fence_iqr": float(q1 - 1.5 * iqr), "upper_fence_iqr": float(q3 + 1.5 * iqr),
    }


print("=" * 90)
print("UNIVARIATE ROBUST STATISTICS (data-driven, no arbitrary thresholds)")
print("=" * 90)
univ = {}
for c in NUM:
    st = robust_stats(df[c])
    univ[c] = st
    print(f"\n{c}:")
    for k, v in st.items():
        print(f"  {k:18s}: {v:.4f}" if isinstance(v, float) else f"  {k:18s}: {v}")

# ---- 2) Threshold selection: flag rate under different rules -----------
print("\n" + "=" * 90)
print("FLAG RATE ANALYSIS — share of fleet flagged under each candidate rule")
print("=" * 90)

candidates = {
    "battery_low_q1_15iqr": (df["battery_voltage"] < univ["battery_voltage"]["lower_fence_iqr"]),
    "battery_low_p05": (df["battery_voltage"] < univ["battery_voltage"]["p05"]),
    "battery_low_3_40": (df["battery_voltage"] < 3.40),
    "energy_high_p95": (df["energy_mah"] > univ["energy_mah"]["p95"]),
    "energy_high_15xmedian": (df["energy_mah"] > 1.5 * univ["energy_mah"]["median"]),
    "noack_ratio_p95": (df["no_ack_events"] / df["events"].replace(0, np.nan) > df.assign(
        r=df["no_ack_events"] / df["events"].replace(0, np.nan))["r"].quantile(0.95)),
    "retrans_ratio_p95": (df["retransmissions"] / df["events"].replace(0, np.nan) > df.assign(
        r=df["retransmissions"] / df["events"].replace(0, np.nan))["r"].quantile(0.95)),
    "resets_ge_p95": (df["resets"] >= univ["resets"]["p95"]),
    "resets_ge_16": (df["resets"] >= 16),
}
for name, mask in candidates.items():
    print(f"  {name:32s}: {int(mask.sum())} / {len(df)}  = {100*mask.mean():.2f}% of fleet")

# ---- 3) Temporal analysis: anomalies per registration month -------------
print("\n" + "=" * 90)
print("TEMPORAL ANALYSIS — risk mix per registration month (no look-ahead leakage)")
print("=" * 90)
df["reg_month"] = pd.to_datetime(df["registration_date"], errors="coerce").dt.to_period("M").astype(str)
tmp = df.dropna(subset=["reg_month"]).copy()
# simple risk proxy: count of univariate flags per device
flags = pd.DataFrame(index=df.index)
flags["batt"] = candidates["battery_low_q1_15iqr"]
flags["energy"] = candidates["energy_high_p95"]
flags["noack"] = candidates["noack_ratio_p95"]
flags["retrans"] = candidates["retrans_ratio_p95"]
flags["resets"] = candidates["resets_ge_p95"]
df = pd.concat([df, flags], axis=1)
df["flag_count"] = df[["batt", "energy", "noack", "retrans", "resets"]].sum(axis=1)

monthly = (tmp.groupby("reg_month")
           .agg(devices=("transponder_id", "size"),
                mean_flags=("flag_count", "mean"),
                pct_multi=("flag_count", lambda s: float((s >= 2).mean())))
           .sort_index())
print(monthly.to_string())

# ---- 4) Correlation matrix -----------------------------------------------
print("\n" + "=" * 90)
print("SPEARMAN CORRELATION (multivariate structure)")
print("=" * 90)
corr = df[NUM + ["flag_count"]].corr(method="spearman")
print(corr.round(3).to_string())

# ---- 5) Save threshold catalogue ---------------------------------------
thresholds = {
    "method": "data-driven robust statistics (median, MAD, IQR fences, p05/p95)",
    "battery_voltage": {
        "low_hard": univ["battery_voltage"]["lower_fence_iqr"],
        "low_soft": univ["battery_voltage"]["p05"],
        "rationale": "IQR lower fence (Q1 − 1.5×IQR) and 5th percentile. Values below indicate degradation vs fleet baseline.",
    },
    "energy_mah": {
        "high": univ["energy_mah"]["p95"],
        "rationale": "95th percentile of consumption; top 5% most-consuming devices.",
    },
    "no_ack_ratio": {
        "high": float(df.assign(r=df["no_ack_events"] / df["events"].replace(0, np.nan))["r"].quantile(0.95)),
        "rationale": "95th percentile of NoAck/Events ratio.",
    },
    "retrans_ratio": {
        "high": float(df.assign(r=df["retransmissions"] / df["events"].replace(0, np.nan))["r"].quantile(0.95)),
        "rationale": "95th percentile of Retrans/Events ratio.",
    },
    "resets": {
        "high": float(univ["resets"]["p95"]),
        "rationale": "95th percentile of reset count (= 16). Devices at/above are in top 5% most-unstable.",
    },
    "univariate": {k: v for k, v in univ.items()},
}
Path("data").mkdir(exist_ok=True)
Path("data/statistical_thresholds.json").write_text(json.dumps(thresholds, indent=2))
print("\nSaved data/statistical_thresholds.json")
