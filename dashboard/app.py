"""Streamlit dashboard for Enterprise Margin Intelligence."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.metrics.margin_metrics import compute_margins, load_data
from src.metrics.diagnostics import get_top_margin_leaks
from src.drivers.attribution import decompose_margin_change
from src.simulation.scenarios import apply_scenario, summarize_scenario


METRIC_OPTIONS = {
    "Gross Margin %": "gross_margin_pct",
    "Contribution Margin %": "contribution_margin_pct",
    "EBITDA-like Margin %": "ebitda_like_margin_pct",
}


def _safe_divide(numer: pd.Series | np.ndarray, denom: pd.Series | np.ndarray) -> np.ndarray:
    numer_arr = np.asarray(numer, dtype="float64")
    denom_arr = np.asarray(denom, dtype="float64")
    return np.where(denom_arr == 0, 0.0, numer_arr / denom_arr)


def _recent_window(df: pd.DataFrame, months_back: int) -> pd.DataFrame:
    df = df.copy()
    df["month"] = pd.to_datetime(df["month"])
    max_month = df["month"].max()
    start_month = max_month - pd.DateOffset(months=months_back - 1)
    return df[df["month"].between(start_month, max_month)]


def _weighted_metric(df: pd.DataFrame, metric: str) -> float:
    return float(_safe_divide((df[metric] * df["net_revenue"]).sum(), df["net_revenue"].sum()))


def _load_data() -> pd.DataFrame:
    try:
        data = load_data()
    except (FileNotFoundError, OSError):
        st.error(
            "Financial data not found. Run the generator first:\n"
            "python -m src.ingestion.generate_synth_data --seed 42"
        )
        st.stop()
    return compute_margins(data)


def _format_pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _format_currency(value: float) -> str:
    return f"${value:,.0f}"


st.set_page_config(page_title="Enterprise Margin Intelligence", layout="wide")

st.title("Enterprise Margin Intelligence")

with st.sidebar:
    st.subheader("Controls")
    metric_label = st.selectbox("Margin metric", list(METRIC_OPTIONS.keys()), index=2)
    metric = METRIC_OPTIONS[metric_label]
    months_back = st.radio("Recent window (months)", [3, 6, 12], index=1, horizontal=True)

    st.subheader("Scenario")
    price_pct = st.slider("Price %", -0.2, 0.2, 0.0, 0.01)
    discount_pct = st.slider("Discount %", -0.2, 0.2, 0.0, 0.01)
    cogs_pct = st.slider("COGS %", -0.2, 0.2, 0.0, 0.01)
    logistics_pct = st.slider("Logistics cost %", -0.2, 0.2, 0.0, 0.01)
    marketing_pct = st.slider("Marketing cost %", -0.2, 0.2, 0.0, 0.01)

    scenario = {
        "price_pct_change": price_pct,
        "discount_pct_change": discount_pct,
        "cogs_pct_change": cogs_pct,
        "logistics_cost_pct_change": logistics_pct,
        "marketing_cost_pct_change": marketing_pct,
    }


df = _load_data()
recent_df = _recent_window(df, months_back)


summary_tab, leaks_tab, drivers_tab, scenario_tab = st.tabs(
    ["Executive Summary", "Margin Leaks", "Driver Attribution", "Scenario Simulator"]
)

with summary_tab:
    st.subheader("Executive Summary")

    net_revenue_recent = recent_df["net_revenue"].sum()
    ebitda_recent = _weighted_metric(recent_df, "ebitda_like_margin_pct")

    region_scores = (
        recent_df.groupby("region_id", as_index=False)
        .apply(lambda g: pd.Series({metric: _weighted_metric(g, metric)}))
        .sort_values(metric, ascending=True)
    )
    worst_region = region_scores.iloc[0]["region_id"] if not region_scores.empty else "N/A"

    k1, k2, k3 = st.columns(3)
    k1.metric("Net Revenue (Recent)", _format_currency(net_revenue_recent))
    k2.metric("EBITDA-like Margin %", _format_pct(ebitda_recent))
    k3.metric("Worst-Performing Region", str(worst_region))

    region_chart = (
        recent_df.groupby("region_id", as_index=False)
        .apply(lambda g: pd.Series({metric: _weighted_metric(g, metric)}))
    )
    region_chart[metric] = region_chart[metric] * 100
    fig = px.bar(region_chart, x="region_id", y=metric, title="Margin % by Region")
    fig.update_layout(yaxis_title="Margin %", xaxis_title="Region")
    st.plotly_chart(fig, use_container_width=True)

with leaks_tab:
    st.subheader("Margin Leaks")

    leaks = get_top_margin_leaks(recent_df, metric=metric, months_back=months_back, n=10)
    leaks[metric] = leaks[metric] * 100
    st.dataframe(leaks, use_container_width=True)

    if not leaks.empty:
        leak_options = [f"{row.product_id} | {row.region_id}" for row in leaks.itertuples()]
        selected = st.selectbox("Select product-region", leak_options)
        selected_product, selected_region = selected.split(" | ")

        trend_df = df[(df["product_id"] == selected_product) & (df["region_id"] == selected_region)].copy()
        trend_df["month"] = pd.to_datetime(trend_df["month"])
        trend_df = trend_df.groupby("month", as_index=False).apply(
            lambda g: pd.Series({metric: _weighted_metric(g, metric)})
        )
        trend_df[metric] = trend_df[metric] * 100

        fig = px.line(trend_df, x="month", y=metric, title="Margin Trend")
        fig.update_layout(yaxis_title="Margin %", xaxis_title="Month")
        st.plotly_chart(fig, use_container_width=True)

with drivers_tab:
    st.subheader("Driver Attribution")

    attribution = decompose_margin_change(df)
    erosion = attribution.head(20)
    erosion_display = erosion.copy()

    pct_cols = [
        "margin_delta",
        "ebitda_like_margin_pct_base",
        "ebitda_like_margin_pct_recent",
        "price_change",
        "discount_rate_change",
        "cogs_inflation",
        "logistics",
        "marketing",
        "support",
        "overhead",
        "mix_effect",
    ]
    for col in pct_cols:
        erosion_display[col] = erosion_display[col] * 100

    st.dataframe(erosion_display, use_container_width=True)

    if not erosion.empty:
        selected = st.selectbox(
            "Select product-region",
            [f"{row.product_id} | {row.region_id}" for row in erosion.itertuples()],
        )
        selected_product, selected_region = selected.split(" | ")
        selected_row = erosion[
            (erosion["product_id"] == selected_product) & (erosion["region_id"] == selected_region)
        ].iloc[0]

        driver_cols = [
            "price_change",
            "discount_rate_change",
            "cogs_inflation",
            "logistics",
            "marketing",
            "support",
            "overhead",
            "mix_effect",
        ]
        driver_values = pd.DataFrame(
            {
                "driver": [col.replace("_", " ").title() for col in driver_cols],
                "contribution": [selected_row[col] * 100 for col in driver_cols],
            }
        )
        fig = px.bar(driver_values, x="driver", y="contribution", title="Driver Contribution (pp)")
        fig.update_layout(yaxis_title="Contribution (pp)", xaxis_title="Driver")
        st.plotly_chart(fig, use_container_width=True)

with scenario_tab:
    st.subheader("Scenario Simulator")

    df_scenario = apply_scenario(df, scenario)
    summary = summarize_scenario(
        df,
        df_scenario,
        group_cols=["region"],
        metric="ebitda_like_margin_pct",
        months_back=months_back,
    )

    summary_display = summary.copy()
    summary_display["baseline_metric"] = summary_display["baseline_metric"] * 100
    summary_display["scenario_metric"] = summary_display["scenario_metric"] * 100
    summary_display["absolute_change"] = summary_display["absolute_change"] * 100
    summary_display["relative_change_pct"] = summary_display["relative_change_pct"] * 100

    st.dataframe(summary_display, use_container_width=True)

    fig = px.bar(
        summary_display,
        x="region_id",
        y="absolute_change",
        title="EBITDA-like Margin Change (pp) by Region",
    )
    fig.update_layout(yaxis_title="Change (pp)", xaxis_title="Region")
    st.plotly_chart(fig, use_container_width=True)
