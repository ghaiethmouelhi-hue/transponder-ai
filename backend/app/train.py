"""CLI: python -m app.train [--file ACT.xlsx] — build the cleaned dataset and train the model."""
from __future__ import annotations

import sys
from pathlib import Path

from .data_processing import load_excel
from . import ml

if __name__ == "__main__":
    xlsx = sys.argv[sys.argv.index("--file") + 1] if "--file" in sys.argv else \
        Path(__file__).resolve().parent.parent.parent / "ACT.xlsx"
    df, stats = load_excel(str(xlsx))
    print(f"clean: {stats['rows_after_dedup']} rows "
          f"({stats['deduplicated']} duplicates removed, {stats['invalid_cells']} invalid cells)")
    meta = ml.train(df)
    print("trained:", meta["trained_at"], f"contamination={meta['contamination']}",
          f"anomaly_rate={meta['anomaly_rate']:.3f}", f"silhouette={meta['silhouette']:.3f}")
