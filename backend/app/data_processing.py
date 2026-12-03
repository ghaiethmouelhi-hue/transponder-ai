"""Data cleaning for transponder Excel files.

Each sheet contains a batch of transponder records. Columns are harmonised,
text values like "3,496V" / "200mAh" are converted to numbers, INVALID cells
become NaN (counted as invalid), and duplicate transponders keep the most
recent registration.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

# Canonical output columns
NUMERIC_COLS = [
    "energy_mah", "battery_voltage", "events", "no_ack_events",
    "timing_packets", "resets", "retransmissions",
]
COLUMNS = ["transponder_id", "segment_id", "segment_pos", "switch_state",
           "registration_date", "production_data", "product_revision",
           *NUMERIC_COLS, "sheet"]

# Header variants seen across sheets -> canonical names
HEADER_MAP = {
    "transponder id": "transponder_id", "transponder_id": "transponder_id",
    "segment id": "segment_id", "segment_id": "segment_id",
    "segment pos": "segment_pos", "segment_pos": "segment_pos",
    "switch state": "switch_state", "switch_state": "switch_state",
    "registration date": "registration_date", "registration_date": "registration_date",
    "production data": "production_data", "production_data": "production_data",
    "energy consumption [mah]": "energy_mah",
    "battery voltage [v]": "battery_voltage",
    "product revision": "product_revision", "product_revision": "product_revision",
    "events": "events", "no ack events": "no_ack_events",
    "timing packets": "timing_packets", "timing packets ": "timing_packets",
    "resets": "resets", "resets ": "resets",
    "retransmissions": "retransmissions", "retransmissions ": "retransmissions",
}

_NUM_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


def _parse_number(value, factor: float = 1.0):
    """Parse "3,496V" -> 3.496, "200mAh" -> 200, None-safe."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return np.nan
    if isinstance(value, (int, float)):
        # Raw Excel cell may already be numeric; keep magnitude as given
        return float(value) * factor if factor != 1.0 else float(value)
    match = _NUM_RE.search(str(value).replace("?", ""))
    return float(match.group(0).replace(",", ".")) * factor if match else np.nan


def _read_sheet(path: str, sheet: str) -> pd.DataFrame:
    raw = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    # Find header row (row containing "transponder")
    header_row = None
    for i in range(min(5, len(raw))):
        values = [str(v).lower().strip() for v in raw.iloc[i].tolist()]
        if any("transponder" in v for v in values):
            header_row = i
            break
    if header_row is None:
        raise ValueError(f"Cannot locate header row in sheet '{sheet}'")

    header = [str(v).lower() for v in raw.iloc[header_row].tolist()]
    cols = [HEADER_MAP.get(n := " ".join(h.replace("\n", " ").split()), n)
            for h in header]
    df = raw.iloc[header_row + 1:].copy()
    df.columns = [c or f"col{j}" for j, c in enumerate(cols)]
    df = df.loc[:, [c in COLUMNS for c in df.columns]]
    df["sheet"] = sheet
    # Drop fully empty rows (all-NaN except sheet)
    body = [c for c in df.columns if c != "sheet"]
    df = df[~df[body].isna().all(axis=1)]
    return df


def _clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    stats = {"total_rows": len(df)}
    df = df.copy()

    # Track invalid cells before conversion
    invalid_mask = df[NUMERIC_COLS].astype(str).apply(
        lambda col: col.str.lower().str.strip().eq("invalid"))
    df[invalid_mask.columns] = df[invalid_mask.columns].mask(invalid_mask)
    stats["invalid_rows"] = invalid_mask.any(axis=1).sum()
    stats["invalid_cells"] = invalid_mask.sum().sum()

    # Strip "\n"/stray prefix like "Transponder ID\n341356" if present
    for col in NUMERIC_COLS:
        df[col] = df[col].map(_parse_number)

    df["transponder_id"] = df["transponder_id"].map(lambda v: str(int(v)) if pd.notna(v) and str(v).replace(".0", "").isdigit() else str(v))
    df["segment_id"] = df["segment_id"].map(_parse_number).astype("Int64")

    # Unix registration date -> datetime, handle "Transponder ID\n1681..." embedded prefixes
    df["registration_ts"] = pd.to_numeric(
        df["registration_date"].map(
            lambda v: _parse_number(str(v)) if pd.notna(v) else np.nan),
        errors="coerce")
    cs_mask = df["registration_ts"] > 1e12  # looks like a timestamp
    df.loc[cs_mask, "registration_ts"] = np.nan  # not a real second epoch
    df["registration_date"] = pd.to_datetime(
        df["registration_ts"].fillna(0), unit="s", errors="coerce")
    df.loc[df["registration_ts"].fillna(0) <= 0, "registration_date"] = pd.NaT
    df.drop(columns="registration_ts", inplace=True)

    df["retransmissions"] = df["retransmissions"].fillna(0)
    df["resets"] = df["resets"].fillna(0)
    df["no_ack_events"] = df["no_ack_events"].fillna(0)
    df["events"] = df["events"].fillna(0)
    df["timing_packets"] = df["timing_packets"].fillna(0)

    # Duplicate transponders: keep the most recent registration, else first
    df["reg_rank"] = df["registration_date"].fillna(pd.Timestamp.min)
    df = (df.sort_values("reg_rank")
            .drop_duplicates("transponder_id", keep="last")
            .drop(columns="reg_rank"))
    stats["deduplicated"] = stats["total_rows"] - len(df)

    # Phase A/B sharing: no_ack is expected when a vehicle interrupts a read,
    # so the meanful signal is no_ack relative to events.
    df["no_ack_ratio"] = df["no_ack_events"] / df["events"].replace(0, np.nan)
    df["retrans_ratio"] = df["retransmissions"] / df["events"].replace(0, np.nan)
    df[["no_ack_ratio", "retrans_ratio"]] = df[["no_ack_ratio", "retrans_ratio"]].fillna(0).clip(upper=2)

    df["segment_id"] = df["segment_id"].astype(str)
    df = df.reset_index(drop=True)
    return df, stats


def load_excel(path: str) -> tuple[pd.DataFrame, dict]:
    """Read every non-empty sheet, harmonise and clean. Returns (df, cleaning_stats)."""
    sheets = []
    xlsx = pd.ExcelFile(path)
    try:
        for sheet in xlsx.sheet_names:
            single = pd.read_excel(xlsx, sheet_name=sheet, header=None, nrows=5, dtype=object)
            if single.dropna(how="all").shape[0] == 0:
                continue
            try:
                sheets.append(_read_sheet(path, sheet))
            except ValueError:
                continue  # sheet without transponder header (empty template sheets)
    finally:
        xlsx.close()
    if not sheets:
        raise ValueError("No valid data sheet found in workbook")
    raw = pd.concat(sheets, ignore_index=True)
    clean, stats = _clean(raw)
    stats["sheets"] = len(sheets)
    stats["rows_after_dedup"] = len(clean)
    return clean, stats
