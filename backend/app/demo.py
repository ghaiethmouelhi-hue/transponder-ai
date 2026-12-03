"""Synthetic demo dataset.

Used only when neither a trained `data/dataset.pkl` nor a source Excel
(`DATASET_XLSX` / `ACT.xlsx`) is available — i.e. on a fresh public deployment
where the real, confidential industrial data is intentionally absent.

The generator produces a realistic fleet (nominal behaviour + a minority of
anomalies) so the dashboard, scoring and diagnostics are fully explorable.
It is clearly a demonstration set: it is NOT the real ACT.xlsx data.
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd


def generate(n: int = 1200, seed: int = 42) -> tuple[pd.DataFrame, dict]:
    rng = np.random.default_rng(seed)

    segments = [73021116, 73021119, 73021040, 73021032, 73021118,
                73021082, 73021023, 73021132, 73021008, 73021013,
                73021060, 73021100]
    seg = rng.choice(segments, size=n)

    battery = np.clip(rng.normal(3.62, 0.11, n), 2.80, 3.92)
    energy = np.clip(rng.lognormal(mean=4.9, sigma=0.45, size=n), 5, 1600)
    events = np.clip(rng.poisson(120, n) + rng.integers(0, 60, n), 1, None)
    timing = np.clip((events * rng.uniform(6, 14, n)).astype(int), 0, None)
    no_ack = np.clip((events * rng.beta(1.2, 14, n)).astype(int), 0, None)
    retrans = np.clip((events * rng.beta(1.0, 40, n)).astype(int), 0, None)
    resets = np.where(rng.random(n) < 0.06,
                      rng.choice([16, 32, 128, 512, 1024], n), 0)

    # Inject a labelled minority of anomalies (~6%): low battery, high energy,
    # high NoAck ratio, high retransmission ratio, device resets.
    k = max(1, int(n * 0.06))
    idx = rng.choice(n, size=k * 5, replace=False)
    battery[idx[:k]] = rng.uniform(2.80, 3.35, k)
    energy[idx[k:2 * k]] = rng.uniform(900, 1600, k)
    no_ack[idx[2 * k:3 * k]] = (events[idx[2 * k:3 * k]] * rng.uniform(0.55, 0.95, k)).astype(int)
    retrans[idx[3 * k:4 * k]] = (events[idx[3 * k:4 * k]] * rng.uniform(2.2, 3.5, k)).astype(int)
    resets[idx[4 * k:]] = rng.choice([128, 512, 1024, 2048], k)

    now = dt.date(2026, 12, 1)
    days = rng.integers(0, 730, n)
    reg_dates = [now - dt.timedelta(days=int(d)) for d in days]

    df = pd.DataFrame({
        "transponder_id": [str(100000 + i) for i in rng.choice(900000, n, replace=False)],
        "segment_id": seg.astype(str),
        "segment_pos": [f"{s}-{p:03d}" for s, p in zip(seg, rng.integers(1, 999, n))],
        "switch_state": rng.choice(["ON", "OFF", "ON", "ON"], n),
        "registration_date": pd.to_datetime(reg_dates),
        "production_data": rng.choice(["2023-01", "2023-06", "2024-02", "2024-09"], n),
        "product_revision": rng.choice(["A", "B", "C"], n, p=[0.5, 0.35, 0.15]),
        "energy_mah": np.round(energy, 1),
        "battery_voltage": np.round(battery, 3),
        "events": events.astype(int),
        "no_ack_events": no_ack.astype(int),
        "timing_packets": timing.astype(int),
        "resets": resets.astype(int),
        "retransmissions": retrans.astype(int),
        "sheet": "DEMO",
    })
    # Ratios used by the ML pipeline and the diagnostics engine.
    df["no_ack_ratio"] = (df["no_ack_events"] / df["events"].replace(0, np.nan)) \
        .fillna(0).clip(upper=2)
    df["retrans_ratio"] = (df["retransmissions"] / df["events"].replace(0, np.nan)) \
        .fillna(0).clip(upper=2)

    stats = {
        "total_rows": int(n),
        "invalid_rows": 0,
        "invalid_cells": 0,
        "deduplicated": 0,
        "sheets": 1,
        "rows_after_dedup": int(n),
        "synthetic": True,
        "note": "Synthetic demonstration dataset — not the real ACT.xlsx data.",
    }
    return df, stats
