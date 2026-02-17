"""Diagnostics for margin performance."""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from .margin_metrics import compute_margins


def _safe_divide(numer: pd.Series | np.ndarray, denom: pd.Series | np.ndarray) -> np.ndarray:
    numer_arr = np.asarray(numer, dtype="float64")
    denom_arr = np.asarray(denom, dtype="float64")
    return np.where(denom_arr == 0, 0.0, numer_arr / denom_arr)


def _ensure_margins(df: pd.DataFrame, metric: str) -> pd.DataFrame:
    if metric in df.columns:
        return df
    return compute_margins(df)


def _recent_window(df: pd.DataFrame, months_back: int) -> pd.DataFrame:
    df = df.copy()
    df["month"] = pd.to_datetime(df["month"])
    max_month = df["month"].max()
    start_month = max_month - pd.DateOffset(months=months_back - 1)
    return df[df["month"].between(start_month, max_month)]


def get_top_margin_leaks(
    df: pd.DataFrame,
    metric: str = "ebitda_like_margin_pct",
    months_back: int = 6,
    n: int = 10,
) -> pd.DataFrame:
    """Return the worst-performing product-region combos in the recent window."""
    df = _ensure_margins(df, metric)
    recent = _recent_window(df, months_back)

    grouped = (
        recent.groupby(["product_id", "region_id"], as_index=False)
        .apply(
            lambda g: pd.Series(
                {
                    metric: _safe_divide((g[metric] * g["net_revenue"]).sum(), g["net_revenue"].sum()),
                    "net_revenue": g["net_revenue"].sum(),
                }
            )
        )
        .reset_index(drop=True)
    )

    return grouped.sort_values(metric, ascending=True).head(n)


def get_margin_trend(df: pd.DataFrame, group_cols: Iterable[str], metric: str) -> pd.DataFrame:
    """Return monthly margin trend for the given grouping and metric."""
    df = _ensure_margins(df, metric)
    df = df.copy()
    df["month"] = pd.to_datetime(df["month"])

    group_cols = list(group_cols)
    group_keys = ["month", *group_cols]

    if metric.endswith("_pct"):
        grouped = df.groupby(group_keys, as_index=False).apply(
            lambda g: pd.Series({metric: _safe_divide((g[metric] * g["net_revenue"]).sum(), g["net_revenue"].sum())})
        )
    else:
        grouped = df.groupby(group_keys, as_index=False)[metric].sum()

    return grouped.sort_values(group_keys)


def get_cost_structure(
    df: pd.DataFrame, group_cols: Iterable[str], months_back: int = 6
) -> pd.DataFrame:
    """Aggregate cost shares for recent months."""
    recent = _recent_window(df, months_back)

    recent = recent.copy()
    recent["cogs_total"] = recent["cogs_material"] + recent["cogs_labor"]
    # Support costs represent service and variable selling effort in this MVP.
    recent["support_total"] = recent["warranty"] + recent["variable_selling"] + recent["r_and_d"]
    recent["overhead_total"] = recent["overhead_allocated"] + recent["opex_allocated"]

    group_keys = list(group_cols)
    grouped = recent.groupby(group_keys, as_index=False).agg(
        {
            "net_revenue": "sum",
            "cogs_total": "sum",
            "freight": "sum",
            "marketing": "sum",
            "support_total": "sum",
            "overhead_total": "sum",
        }
    )

    grouped["cogs_share"] = _safe_divide(grouped["cogs_total"], grouped["net_revenue"])
    grouped["logistics_share"] = _safe_divide(grouped["freight"], grouped["net_revenue"])
    grouped["marketing_share"] = _safe_divide(grouped["marketing"], grouped["net_revenue"])
    grouped["support_share"] = _safe_divide(grouped["support_total"], grouped["net_revenue"])
    grouped["overhead_share"] = _safe_divide(grouped["overhead_total"], grouped["net_revenue"])

    return grouped
