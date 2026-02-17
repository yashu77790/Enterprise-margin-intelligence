"""Scenario simulation for margin impact analysis."""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from src.metrics.margin_metrics import compute_margins


def _safe_divide(numer: pd.Series | np.ndarray, denom: pd.Series | np.ndarray) -> np.ndarray:
    numer_arr = np.asarray(numer, dtype="float64")
    denom_arr = np.asarray(denom, dtype="float64")
    return np.where(denom_arr == 0, 0.0, numer_arr / denom_arr)


def _normalize_group_cols(df: pd.DataFrame, group_cols: Iterable[str]) -> list[str]:
    """Map friendly group names to existing columns when possible."""
    group_cols = list(group_cols)
    resolved = []
    for col in group_cols:
        if col in df.columns:
            resolved.append(col)
            continue
        if col == "region" and "region_id" in df.columns:
            resolved.append("region_id")
            continue
        if col == "product" and "product_id" in df.columns:
            resolved.append("product_id")
            continue
        if col == "channel" and "channel_id" in df.columns:
            resolved.append("channel_id")
            continue
        resolved.append(col)
    return resolved


def _recent_window(df: pd.DataFrame, months_back: int) -> pd.DataFrame:
    df = df.copy()
    df["month"] = pd.to_datetime(df["month"])
    max_month = df["month"].max()
    start_month = max_month - pd.DateOffset(months=months_back - 1)
    return df[df["month"].between(start_month, max_month)]


def _cap_margin_pct(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure margin percentage metrics do not go below -100%."""
    df = df.copy()
    for col in ["gross_margin_pct", "contribution_margin_pct", "ebitda_like_margin_pct"]:
        if col in df.columns:
            df[col] = df[col].clip(lower=-1.0)
    return df


def apply_scenario(df: pd.DataFrame, scenario: dict) -> pd.DataFrame:
    """Apply a scenario to the financials and recompute margins.

    Scenario keys are optional and represent point changes in cost or price drivers:
    - logistics_cost_pct_change: % change to freight costs
    - marketing_cost_pct_change: % change to marketing costs
    - cogs_pct_change: % change to material + labor costs
    - support_cost_pct_change: % change to warranty + variable selling + R&D
    - overhead_pct_change: % change to overhead + opex allocated
    - price_pct_change: % change to gross revenue
    - discount_pct_change: % change to discount amount (discounts)

    Business interpretation: use these levers to model directional impacts
    from operational cost programs, pricing actions, or commercial pressure.
    """
    scenario = scenario or {}
    out = df.copy()

    price_change = scenario.get("price_pct_change", 0.0)
    discount_change = scenario.get("discount_pct_change", 0.0)
    logistics_change = scenario.get("logistics_cost_pct_change", 0.0)
    marketing_change = scenario.get("marketing_cost_pct_change", 0.0)
    cogs_change = scenario.get("cogs_pct_change", 0.0)
    support_change = scenario.get("support_cost_pct_change", 0.0)
    overhead_change = scenario.get("overhead_pct_change", 0.0)

    out["gross_revenue"] = out["gross_revenue"] * (1 + price_change)

    discount_col = "discounts" if "discounts" in out.columns else "discount_amount"
    if discount_col in out.columns:
        out[discount_col] = out[discount_col] * (1 + discount_change)

    out["net_revenue"] = (
        out["gross_revenue"] - out[discount_col] - out["returns"]
    ).clip(lower=0.0)

    out["cogs_material"] = out["cogs_material"] * (1 + cogs_change)
    out["cogs_labor"] = out["cogs_labor"] * (1 + cogs_change)
    out["freight"] = out["freight"] * (1 + logistics_change)
    out["marketing"] = out["marketing"] * (1 + marketing_change)

    out["warranty"] = out["warranty"] * (1 + support_change)
    out["variable_selling"] = out["variable_selling"] * (1 + support_change)
    out["r_and_d"] = out["r_and_d"] * (1 + support_change)

    out["overhead_allocated"] = out["overhead_allocated"] * (1 + overhead_change)
    out["opex_allocated"] = out["opex_allocated"] * (1 + overhead_change)

    out = compute_margins(out)
    out = _cap_margin_pct(out)

    return out


def _aggregate_metric(df: pd.DataFrame, group_cols: list[str], metric: str) -> pd.DataFrame:
    if metric.endswith("_pct"):
        agg = df.groupby(group_cols, as_index=False).apply(
            lambda g: pd.Series({metric: _safe_divide((g[metric] * g["net_revenue"]).sum(), g["net_revenue"].sum())})
        )
        return agg

    return df.groupby(group_cols, as_index=False)[metric].sum()


def summarize_scenario(
    df_baseline: pd.DataFrame,
    df_scenario: pd.DataFrame,
    group_cols: Iterable[str] | None = None,
    metric: str = "ebitda_like_margin_pct",
    months_back: int = 6,
) -> pd.DataFrame:
    """Summarize baseline vs scenario impacts for recent months.

    Business interpretation: highlights where scenario levers expand or erode margin.
    """
    if group_cols is None:
        group_cols = ["region"]

    base_recent = _recent_window(df_baseline, months_back)
    scen_recent = _recent_window(df_scenario, months_back)

    group_cols = _normalize_group_cols(base_recent, group_cols)

    base_agg = _aggregate_metric(base_recent, group_cols, metric).rename(
        columns={metric: "baseline_metric"}
    )
    scen_agg = _aggregate_metric(scen_recent, group_cols, metric).rename(
        columns={metric: "scenario_metric"}
    )

    merged = base_agg.merge(scen_agg, on=group_cols, how="inner")
    merged["absolute_change"] = merged["scenario_metric"] - merged["baseline_metric"]
    merged["relative_change_pct"] = _safe_divide(merged["absolute_change"], merged["baseline_metric"])

    return merged


def run_scenarios(
    df: pd.DataFrame,
    scenarios: dict[str, dict],
    group_cols: Iterable[str] | None = None,
    months_back: int = 6,
) -> pd.DataFrame:
    """Run multiple named scenarios and return a comparison table."""
    if group_cols is None:
        group_cols = ["region"]

    rows = []
    for name, scenario in scenarios.items():
        df_s = apply_scenario(df, scenario)
        summary = summarize_scenario(
            df,
            df_s,
            group_cols=group_cols,
            metric="ebitda_like_margin_pct",
            months_back=months_back,
        )
        summary.insert(0, "scenario", name)
        rows.append(summary)

    if not rows:
        return pd.DataFrame()

    return pd.concat(rows, ignore_index=True)
