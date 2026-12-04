"""Operations Research — selective maintenance scheduling (MILP).

This is the decision layer that complements the ML anomaly detector: the model
in ``ml.py`` *ranks* devices by risk, this module *decides* which interventions
to perform, on which day, under limited resources.

Formulation (0-1 integer linear program solved with CBC via PuLP)
-----------------------------------------------------------------
Sets
    I : candidate transponders (risk level Critical / High / Medium / Low)
    T : planning days  {0, ..., H-1}

Parameters
    p_i    priority of device i  = risk_score_i + bonus(risk_level)
    d_i    intervention duration (hours), by risk level
    c_i    intervention cost, by risk level
    L_i    deadline (last allowed day index), by risk level
    CAP    labour capacity per day = technicians x hours/day/tech
    B      spare-parts / intervention budget

Variables
    x[i,t] in {0,1}   device i is scheduled on day t
    y[i]   in {0,1}   device i is selected at all

Objective
    maximise  sum_i p_i * y_i  -  eps * sum_{i,t} t * x[i,t]
    (cover the most risk; softly prefer earlier intervention)

Constraints
    (1) sum_t x[i,t] = y[i]                         one slot per selected device
    (2) x[i,t] = 0 for t > L_i                      hard risk-based deadlines
    (3) sum_i d_i * x[i,t] <= CAP                   daily labour capacity
    (4) sum_i c_i * y_i <= B                        budget
"""
from __future__ import annotations

import datetime as dt
from typing import Any

import pandas as pd
import pulp

DEFAULTS = {
    "horizon_days": 5,
    "technicians": 2,
    "hours_per_day_per_tech": 8.0,
    "budget": 2500.0,
    "max_candidates": 30,
}

# duration / cost / deadline (days from today, 1 = tomorrow) / priority bonus
RISK_META = {
    "Critical":    {"duration_h": 3.0, "cost": 220.0, "due": 1, "bonus": 40.0},
    "High Risk":   {"duration_h": 2.0, "cost": 160.0, "due": 2, "bonus": 25.0},
    "Medium Risk": {"duration_h": 1.5, "cost": 110.0, "due": 4, "bonus": 10.0},
    "Low Risk":    {"duration_h": 1.0, "cost": 70.0,  "due": 5, "bonus": 0.0},
}
CANDIDATE_LEVELS = ["Critical", "High Risk", "Medium Risk", "Low Risk"]


def _diag_text(row: pd.Series) -> str:
    diags = row.get("diagnostics")
    if isinstance(diags, list) and diags:
        first = diags[0]
        if isinstance(first, dict):
            return str(first.get("diagnostic") or first.get("code") or "")
    return ""


def get_constraints(df: pd.DataFrame) -> dict:
    """Expose defaults and the candidate pool for the UI form."""
    d = df.dropna(subset=["risk_score"]) if "risk_score" in df.columns else df
    by_level = {lvl: int((d["risk_level"] == lvl).sum())
                for lvl in CANDIDATE_LEVELS} if "risk_level" in d.columns else {}
    ready = d[d["risk_level"].isin(CANDIDATE_LEVELS)] if "risk_level" in d.columns else d
    return {
        "defaults": DEFAULTS,
        "risk_meta": RISK_META,
        "available": {
            "candidates": int(len(ready)),
            "by_level": by_level,
        },
    }


def _prepare_candidates(df: pd.DataFrame, max_candidates: int) -> list[dict]:
    if "risk_level" not in df.columns or "risk_score" not in df.columns:
        return []
    d = df.dropna(subset=["risk_score"]).copy()
    d = d[d["risk_level"].isin(CANDIDATE_LEVELS)]
    d = d.sort_values("risk_score", ascending=False).head(max_candidates)

    items: list[dict] = []
    for _, r in d.iterrows():
        lvl = str(r["risk_level"])
        meta = RISK_META.get(lvl, RISK_META["Low Risk"])
        score = float(r["risk_score"])
        items.append({
            "transponder_id": str(r.get("transponder_id", "")),
            "segment_id": str(r.get("segment_id", "")),
            "segment_pos": str(r.get("segment_pos", "") or ""),
            "risk_level": lvl,
            "risk_score": round(score, 1),
            "priority": round(score + meta["bonus"], 1),
            "duration_h": float(meta["duration_h"]),
            "cost": float(meta["cost"]),
            "deadline": int(meta["due"]),
            "diagnostic": _diag_text(r),
        })
    return items


def _kpis(items, chosen, H, cap, budget) -> dict:
    total_prio = sum(i["priority"] for i in items)
    cov_prio = sum(i["priority"] for i in chosen)
    hours = sum(i["duration_h"] for i in chosen)
    cost = sum(i["cost"] for i in chosen)
    return {
        "candidates": len(items),
        "selected": len(chosen),
        "coverage_pct": round(100.0 * len(chosen) / len(items), 1) if items else 0.0,
        "priority_total": round(total_prio, 1),
        "priority_covered": round(cov_prio, 1),
        "priority_covered_pct": round(100.0 * cov_prio / total_prio, 1) if total_prio else 0.0,
        "total_hours": round(hours, 1),
        "capacity_hours": round(cap * H, 1),
        "hours_util_pct": round(100.0 * hours / (cap * H), 1) if cap * H else 0.0,
        "total_cost": round(cost, 1),
        "budget": round(budget, 1),
        "budget_util_pct": round(100.0 * cost / budget, 1) if budget else 0.0,
    }


def _per_day(chosen, H, cap) -> list[dict]:
    today = dt.date.today()
    out = []
    for t in range(H):
        rows = [c for c in chosen if c["day_index"] == t]
        hours = sum(c["duration_h"] for c in rows)
        out.append({
            "day": t + 1,
            "date": (today + dt.timedelta(days=t + 1)).isoformat(),
            "devices": len(rows),
            "hours": round(hours, 1),
            "capacity_hours": round(cap, 1),
            "utilization_pct": round(100.0 * hours / cap, 1) if cap else 0.0,
        })
    return out


def _schedule(chosen, H) -> list[dict]:
    today = dt.date.today()
    rows = sorted(chosen, key=lambda c: (c["day_index"], -c["risk_score"]))
    for c in rows:
        c["day"] = c["day_index"] + 1
        c["date"] = (today + dt.timedelta(days=c["day_index"] + 1)).isoformat()
    return rows


def _greedy(items, H, cap, budget):
    """Natural human heuristic: pick highest priority first, earliest slot."""
    day_hours = [0.0] * H
    used_budget = 0.0
    chosen = []
    for idx in sorted(range(len(items)), key=lambda i: -items[i]["priority"]):
        it = items[idx]
        last = min(it["deadline"] - 1, H - 1)
        for t in range(last + 1):
            if (day_hours[t] + it["duration_h"] <= cap + 1e-9 and
                    used_budget + it["cost"] <= budget + 1e-9):
                day_hours[t] += it["duration_h"]
                used_budget += it["cost"]
                chosen.append({**it, "day_index": t})
                break
    return chosen


def optimize(df: pd.DataFrame, params: dict | None = None) -> dict:
    p = {**DEFAULTS, **(params or {})}
    H = max(1, min(30, int(p["horizon_days"])))
    T = max(1, min(50, int(p["technicians"])))
    hpd = max(1.0, min(24.0, float(p["hours_per_day_per_tech"])))
    budget = max(0.0, float(p["budget"]))
    maxc = max(1, min(200, int(p["max_candidates"])))
    cap = T * hpd

    items = _prepare_candidates(df, maxc)

    if not items:
        return {
            "params": {"horizon_days": H, "technicians": T,
                       "hours_per_day_per_tech": hpd, "budget": budget,
                       "max_candidates": maxc},
            "solver": {"name": "CBC (PuLP)", "status": "No candidates",
                       "objective": 0.0, "variables": 0, "constraints": 0},
            "kpis": _kpis([], [], H, cap, budget),
            "baseline": _kpis([], [], H, cap, budget),
            "improvement": {"selected_gain": 0, "priority_points_gain": 0.0},
            "per_day": _per_day([], H, cap),
            "schedule": [],
        }

    prob = pulp.LpProblem("selective_maintenance", pulp.LpMaximize)
    y: dict[int, Any] = {}
    x: dict[tuple[int, int], Any] = {}

    for i, it in enumerate(items):
        y[i] = pulp.LpVariable(f"y_{i}", cat="Binary")
        last = min(it["deadline"] - 1, H - 1)
        days = list(range(last + 1))
        for t in days:
            x[(i, t)] = pulp.LpVariable(f"x_{i}_{t}", cat="Binary")
        prob += pulp.lpSum(x[(i, t)] for t in days) == y[i], f"one_slot_{i}"

    for t in range(H):
        prob += (pulp.lpSum(it["duration_h"] * x[(i, t)]
                            for i, it in enumerate(items) if (i, t) in x) <= cap,
                 f"capacity_day_{t}")

    prob += pulp.lpSum(it["cost"] * y[i] for i, it in enumerate(items)) <= budget, "budget"

    # Cover the most risk, with a small tie-break to schedule earlier.
    prob += (pulp.lpSum(it["priority"] * y[i] for i, it in enumerate(items))
             - 0.5 * pulp.lpSum(t * x[(i, t)] for (i, t) in x))

    solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=20)
    status = prob.solve(solver)

    chosen = []
    if pulp.LpStatus[status] in ("Optimal", "Not Solved", "Time limit"):
        for i, it in enumerate(items):
            if y[i].value() is not None and y[i].value() > 0.5:
                day_idx = next((t for t in range(H)
                                if (i, t) in x and x[(i, t)].value() and x[(i, t)].value() > 0.5), None)
                if day_idx is not None:
                    chosen.append({**it, "day_index": day_idx})

    milp_kpis = _kpis(items, chosen, H, cap, budget)
    greedy_chosen = _greedy(items, H, cap, budget)
    greedy_kpis = _kpis(items, greedy_chosen, H, cap, budget)

    n_vars = len(y) + len(x)
    n_cons = len(prob.constraints)

    return {
        "params": {"horizon_days": H, "technicians": T,
                   "hours_per_day_per_tech": hpd, "budget": budget,
                   "max_candidates": maxc},
        "solver": {
            "name": "CBC (PuLP)", "status": pulp.LpStatus[status],
            "objective": round(float(pulp.value(prob.objective) or 0.0), 2),
            "variables": n_vars, "constraints": n_cons,
        },
        "kpis": milp_kpis,
        "baseline": greedy_kpis,
        "improvement": {
            "selected_gain": milp_kpis["selected"] - greedy_kpis["selected"],
            "priority_points_gain": round(
                milp_kpis["priority_covered"] - greedy_kpis["priority_covered"], 1),
        },
        "per_day": _per_day(chosen, H, cap),
        "schedule": _schedule(chosen, H),
    }
