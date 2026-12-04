"""Tests for the operations-research scheduling module (MILP)."""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(__file__))

from app.optimization import optimize, get_constraints, RISK_META

LEVELS = ["Critical", "High Risk", "Medium Risk", "Low Risk"]


def _frame(n: int = 20) -> pd.DataFrame:
    rows = []
    for i in range(n):
        rows.append({
            "transponder_id": f"T{i:03d}",
            "segment_id": "SEG-1",
            "segment_pos": f"POS-{i}",
            "risk_level": LEVELS[i % 4],
            "risk_score": float(100 - i),
            "diagnostics": [{
                "fault": "no_ack", "severity": "high",
                "diagnostic": "Test diagnostic", "solution": "Test solution",
            }],
        })
    return pd.DataFrame(rows)


def test_constraints_counts():
    c = get_constraints(_frame(20))
    assert c["available"]["candidates"] == 20
    assert set(c["available"]["by_level"]) == set(RISK_META)


def test_empty_candidates_is_graceful():
    df = _frame(5)
    df["risk_level"] = "Normal"
    res = optimize(df)
    assert res["kpis"]["selected"] == 0
    assert res["schedule"] == []


def test_status_optimal_and_one_slot_per_device():
    res = optimize(_frame(20), {
        "horizon_days": 3, "technicians": 1,
        "hours_per_day_per_tech": 4, "budget": 1000, "max_candidates": 20,
    })
    assert res["solver"]["status"] == "Optimal"
    ids = [s["transponder_id"] for s in res["schedule"]]
    assert len(ids) == len(set(ids))


def test_capacity_budget_and_deadlines():
    res = optimize(_frame(30), {
        "horizon_days": 5, "technicians": 2,
        "hours_per_day_per_tech": 6, "budget": 1800, "max_candidates": 30,
    })
    assert res["kpis"]["total_hours"] <= res["kpis"]["capacity_hours"] + 1e-6
    assert res["kpis"]["total_cost"] <= res["kpis"]["budget"] + 1e-6
    for d in res["per_day"]:
        assert d["hours"] <= d["capacity_hours"] + 1e-6
    for s in res["schedule"]:
        assert 1 <= s["day"] <= s["deadline"] <= res["params"]["horizon_days"]


def test_budget_is_respected_when_tight():
    res = optimize(_frame(30), {
        "horizon_days": 5, "technicians": 10,
        "hours_per_day_per_tech": 24, "budget": 220, "max_candidates": 30,
    })
    assert res["kpis"]["total_cost"] <= 220 + 1e-6
    assert res["kpis"]["selected"] >= 1


def test_milp_covers_at_least_as_much_priority_as_greedy():
    res = optimize(_frame(40), {
        "horizon_days": 4, "technicians": 2,
        "hours_per_day_per_tech": 6, "budget": 1800, "max_candidates": 40,
    })
    assert res["kpis"]["priority_covered"] >= res["baseline"]["priority_covered"] - 1e-6
