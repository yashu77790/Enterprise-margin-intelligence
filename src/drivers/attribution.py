"""Margin driver attribution utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.metrics.margin_metrics import compute_margins


def _safe_divide(numer: pd.Series | np.ndarray, denom: pd.Series | np.ndarray) -> np.ndarray:
    numer_arr = np.asarray(numer, dtype="float64")
    denom_arr = np.asarray(denom, dtype="float64")
    return np.where(denom_arr == 0, 0.0, numer_arr / denom_arr)


def _summarize_period(df: pd.DataFrame) -> pd.DataFrame:
    grouped = df.groupby(["product_id", "region_id"], as_index=False).sum(numeric_only=True)

    grouped["avg_realized_price"] = _safe_divide(grouped["net_revenue"], grouped["units_sold"])
    grouped["avg_list_price"] = _safe_divide(grouped["gross_revenue"], grouped["units_sold"])
    grouped["discount_rate"] = _safe_divide(grouped["discounts"], grouped["gross_revenue"])

    grouped["cogs_rate"] = _safe_divide(
        grouped["cogs_material"] + grouped["cogs_labor"], grouped["net_revenue"]
    )
    grouped["logistics_rate"] = _safe_divide(grouped["freight"], grouped["net_revenue"])
    grouped["marketing_rate"] = _safe_divide(grouped["marketing"], grouped["net_revenue"])
    grouped["support_rate"] = _safe_divide(
        grouped["warranty"] + grouped["variable_selling"] + grouped["r_and_d"], grouped["net_revenue"]
    )
    grouped["overhead_rate"] = _safe_divide(
        grouped["overhead_allocated"] + grouped["opex_allocated"], grouped["net_revenue"]
    )

    grouped["ebitda_like_margin"] = (
        grouped["net_revenue"]
        - grouped["cogs_material"]
        - grouped["cogs_labor"]
        - grouped["freight"]
        - grouped["warranty"]
        - grouped["variable_selling"]
        - grouped["marketing"]
        - grouped["r_and_d"]
        - grouped["overhead_allocated"]
        - grouped["opex_allocated"]
    )
    grouped["ebitda_like_margin_pct"] = _safe_divide(grouped["ebitda_like_margin"], grouped["net_revenue"])

    return grouped


def decompose_margin_change(
    df: pd.DataFrame, base_period_months: int = 6, recent_period_months: int = 6
) -> pd.DataFrame:
    """Decompose EBITDA-like margin change between base and recent periods.

    Attribution is a heuristic: it surfaces directional drivers and leaves the residual
    as mix_effect when interactions overlap.
    """
    df = compute_margins(df)
    df = df.copy()
    df["month"] = pd.to_datetime(df["month"])

    max_month = df["month"].max()
    recent_start = max_month - pd.DateOffset(months=recent_period_months - 1)
    base_end = recent_start - pd.DateOffset(months=1)
    base_start = base_end - pd.DateOffset(months=base_period_months - 1)

    base_df = df[df["month"].between(base_start, base_end)]
    recent_df = df[df["month"].between(recent_start, max_month)]

    base = _summarize_period(base_df).add_suffix("_base")
    recent = _summarize_period(recent_df).add_suffix("_recent")

    merged = base.merge(
        recent,
        left_on=["product_id_base", "region_id_base"],
        right_on=["product_id_recent", "region_id_recent"],
        how="inner",
    )

    merged["product_id"] = merged["product_id_base"]
    merged["region_id"] = merged["region_id_base"]

    merged["margin_delta"] = (
        merged["ebitda_like_margin_pct_recent"] - merged["ebitda_like_margin_pct_base"]
    )

    # Pricing and discount effects are approximated from realized price and discount shifts.
    merged["price_change"] = _safe_divide(
        merged["avg_realized_price_recent"] - merged["avg_realized_price_base"],
        merged["avg_realized_price_base"],
    )
    merged["discount_rate_change"] = -(
        merged["discount_rate_recent"] - merged["discount_rate_base"]
    )

    merged["cogs_inflation"] = -(merged["cogs_rate_recent"] - merged["cogs_rate_base"])
    merged["logistics"] = -(merged["logistics_rate_recent"] - merged["logistics_rate_base"])
    merged["marketing"] = -(merged["marketing_rate_recent"] - merged["marketing_rate_base"])
    merged["support"] = -(merged["support_rate_recent"] - merged["support_rate_base"])
    merged["overhead"] = -(merged["overhead_rate_recent"] - merged["overhead_rate_base"])

    driver_cols = [
        "price_change",
        "discount_rate_change",
        "cogs_inflation",
        "logistics",
        "marketing",
        "support",
        "overhead",
    ]
    merged["mix_effect"] = merged["margin_delta"] - merged[driver_cols].sum(axis=1)

    output_cols = [
        "product_id",
        "region_id",
        "margin_delta",
        "ebitda_like_margin_pct_base",
        "ebitda_like_margin_pct_recent",
        *driver_cols,
        "mix_effect",
    ]

    return merged[output_cols].sort_values("margin_delta", ascending=True)
