"""Margin metric utilities."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def _safe_divide(numer: pd.Series | np.ndarray, denom: pd.Series | np.ndarray) -> np.ndarray:
    """Avoid division-by-zero by returning 0 where denom is 0."""
    numer_arr = np.asarray(numer, dtype="float64")
    denom_arr = np.asarray(denom, dtype="float64")
    return np.where(denom_arr == 0, 0.0, numer_arr / denom_arr)


def load_data() -> pd.DataFrame:
    """Load the processed financials dataset."""
    root = Path(__file__).resolve().parents[2]
    data_path = root / "data" / "processed" / "financials_enriched.parquet"
    return pd.read_parquet(data_path)


def compute_margins(df: pd.DataFrame) -> pd.DataFrame:
    """Add margin dollars and margin percentages to the dataset."""
    out = df.copy()

    out["gross_margin"] = (
        out["net_revenue"]
        - out["cogs_material"]
        - out["cogs_labor"]
        - out["freight"]
        - out["warranty"]
    )

    out["contribution_margin"] = out["gross_margin"] - out["variable_selling"] - out["marketing"]

    out["ebitda_like_margin"] = (
        out["contribution_margin"]
        - out["r_and_d"]
        - out["overhead_allocated"]
        - out["opex_allocated"]
    )

    out["gross_margin_pct"] = _safe_divide(out["gross_margin"], out["net_revenue"])
    out["contribution_margin_pct"] = _safe_divide(out["contribution_margin"], out["net_revenue"])
    out["ebitda_like_margin_pct"] = _safe_divide(out["ebitda_like_margin"], out["net_revenue"])

    return out
