"""Synthetic data generator for margin intelligence MVP."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


SCHEMA_COLUMNS = [
    "month",
    "product_id",
    "region_id",
    "channel_id",
    "units_sold",
    "list_price",
    "gross_revenue",
    "discounts",
    "returns",
    "net_revenue",
    "cogs_material",
    "cogs_labor",
    "freight",
    "warranty",
    "variable_selling",
    "marketing",
    "r_and_d",
    "overhead_pool",
    "overhead_allocated",
    "opex_allocated",
    "period_days",
    "data_source",
    "load_timestamp",
]


def generate_dimensions(rng: np.random.Generator, today: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    product_ids = [f"P{i:03d}" for i in range(1, 51)]
    categories = rng.choice(["Core", "Premium", "Low-Margin"], size=50, p=[0.5, 0.3, 0.2])
    lifecycle = rng.choice(["Launch", "Growth", "Mature", "Sunset"], size=50, p=[0.1, 0.4, 0.4, 0.1])

    launch_start = today - pd.DateOffset(years=8)
    launch_end = today - pd.DateOffset(months=6)
    launch_days = (launch_end - launch_start).days
    launch_offsets = rng.integers(0, max(1, launch_days), size=50)
    launch_dates = (launch_start + pd.to_timedelta(launch_offsets, unit="D")).date

    cost_ranges = {
        "Core": (40, 85),
        "Premium": (85, 170),
        "Low-Margin": (20, 55),
    }
    base_unit_cost = np.array([rng.uniform(*cost_ranges[cat]) for cat in categories])

    line_map = {
        "Core": ["Core-A", "Core-B", "Core-C"],
        "Premium": ["Premium-X", "Premium-Y"],
        "Low-Margin": ["Value-1", "Value-2"],
    }
    product_line = [rng.choice(line_map[cat]) for cat in categories]

    dim_product = pd.DataFrame(
        {
            "product_id": product_ids,
            "product_name": [f"Product {pid}" for pid in product_ids],
            "product_family": categories,
            "product_line": product_line,
            "lifecycle_stage": lifecycle,
            "launch_date": launch_dates,
            "is_active": rng.choice([True, False], size=50, p=[0.9, 0.1]),
            "product_category": categories,
            "base_unit_cost": base_unit_cost.round(2),
        }
    )

    dim_region = pd.DataFrame(
        [
            {
                "region_id": "R01",
                "region_name": "North America",
                "country": "USA",
                "geo_group": "NA",
                "currency_code": "USD",
                "region_type": "Core",
                "avg_logistics_multiplier": 1.0,
            },
            {
                "region_id": "R02",
                "region_name": "Europe",
                "country": "Germany",
                "geo_group": "EMEA",
                "currency_code": "EUR",
                "region_type": "Core",
                "avg_logistics_multiplier": 1.05,
            },
            {
                "region_id": "R03",
                "region_name": "APAC",
                "country": "China",
                "geo_group": "APAC",
                "currency_code": "CNY",
                "region_type": "Core",
                "avg_logistics_multiplier": 1.1,
            },
            {
                "region_id": "R04",
                "region_name": "Latin America",
                "country": "Brazil",
                "geo_group": "LATAM",
                "currency_code": "BRL",
                "region_type": "Emerging",
                "avg_logistics_multiplier": 1.2,
            },
            {
                "region_id": "R05",
                "region_name": "Middle East & Africa",
                "country": "UAE",
                "geo_group": "EMEA",
                "currency_code": "AED",
                "region_type": "Emerging",
                "avg_logistics_multiplier": 1.25,
            },
            {
                "region_id": "R06",
                "region_name": "ANZ",
                "country": "Australia",
                "geo_group": "APAC",
                "currency_code": "AUD",
                "region_type": "Core",
                "avg_logistics_multiplier": 1.08,
            },
        ]
    )

    dim_channel = pd.DataFrame(
        [
            {
                "channel_id": "C01",
                "channel_name": "Direct",
                "channel_type": "Direct",
                "is_direct": True,
                "avg_discount_rate": 0.04,
            },
            {
                "channel_id": "C02",
                "channel_name": "Partner",
                "channel_type": "Partner",
                "is_direct": False,
                "avg_discount_rate": 0.12,
            },
            {
                "channel_id": "C03",
                "channel_name": "Online",
                "channel_type": "Marketplace",
                "is_direct": False,
                "avg_discount_rate": 0.08,
            },
            {
                "channel_id": "C04",
                "channel_name": "Enterprise",
                "channel_type": "Direct",
                "is_direct": True,
                "avg_discount_rate": 0.06,
            },
        ]
    )

    return dim_product, dim_region, dim_channel


def generate_fact(
    rng: np.random.Generator,
    dim_product: pd.DataFrame,
    dim_region: pd.DataFrame,
    dim_channel: pd.DataFrame,
    today: pd.Timestamp,
) -> pd.DataFrame:
    end_month = today.replace(day=1)
    start_month = end_month - pd.DateOffset(months=23)
    months = pd.date_range(start=start_month, end=end_month, freq="MS")
    month_index = pd.DataFrame({"month": months, "month_index": np.arange(len(months))})

    index = pd.MultiIndex.from_product(
        [months, dim_product["product_id"], dim_region["region_id"], dim_channel["channel_id"]],
        names=["month", "product_id", "region_id", "channel_id"],
    )
    fact = index.to_frame(index=False)
    fact = fact.merge(month_index, on="month", how="left")

    fact = fact.merge(
        dim_product[["product_id", "product_category", "base_unit_cost"]], on="product_id", how="left"
    )
    fact = fact.merge(
        dim_region[["region_id", "region_type", "avg_logistics_multiplier", "region_name"]],
        on="region_id",
        how="left",
    )
    fact = fact.merge(
        dim_channel[["channel_id", "avg_discount_rate", "channel_name"]], on="channel_id", how="left"
    )

    price_ranges = {
        "Core": (120, 200),
        "Premium": (220, 350),
        "Low-Margin": (60, 110),
    }
    base_list_price = {
        pid: rng.uniform(*price_ranges[cat])
        for pid, cat in zip(dim_product["product_id"], dim_product["product_category"], strict=True)
    }
    fact["base_list_price"] = fact["product_id"].map(base_list_price)

    demand_ranges = {
        "Core": (300, 800),
        "Premium": (150, 500),
        "Low-Margin": (600, 1200),
    }
    base_units = {
        pid: rng.integers(*demand_ranges[cat])
        for pid, cat in zip(dim_product["product_id"], dim_product["product_category"], strict=True)
    }
    fact["base_units"] = fact["product_id"].map(base_units)

    region_multiplier = fact["region_type"].map({"Core": 1.0, "Emerging": 0.8})
    channel_multiplier = fact["channel_name"].map(
        {"Direct": 1.0, "Partner": 0.85, "Online": 0.9, "Enterprise": 1.2}
    )
    seasonality = 1 + 0.05 * np.sin(2 * np.pi * fact["month_index"] / 12)

    mix_shift = np.where(
        fact["month_index"] >= 18,
        np.where(fact["product_category"] == "Low-Margin", 1.35, 0.85),
        1.0,
    )

    noise = rng.lognormal(mean=0.0, sigma=0.15, size=len(fact))
    units = fact["base_units"] * region_multiplier * channel_multiplier * seasonality * mix_shift * noise
    fact["units_sold"] = np.maximum(1, np.round(units)).astype(int)

    price_noise = rng.normal(0.0, 0.02, size=len(fact))
    fact["list_price"] = (fact["base_list_price"] * (1 + 0.001 * fact["month_index"] + price_noise)).clip(5)

    fact["gross_revenue"] = fact["units_sold"] * fact["list_price"]

    category_discount = fact["product_category"].map({"Core": 0.02, "Premium": 0.01, "Low-Margin": 0.04})
    discount_pressure_regions = {"R02", "R05"}
    discount_pressure = np.where(
        (fact["region_id"].isin(discount_pressure_regions)) & (fact["month_index"] >= 9),
        0.05,
        0.0,
    )
    discount_noise = rng.normal(0.0, 0.01, size=len(fact))
    discount_rate = (
        fact["avg_discount_rate"] + category_discount + discount_pressure + discount_noise
    ).clip(0.01, 0.45)

    fact["discounts"] = fact["gross_revenue"] * discount_rate

    return_rate = (
        fact["product_category"].map({"Core": 0.012, "Premium": 0.01, "Low-Margin": 0.018})
        + rng.normal(0.0, 0.003, size=len(fact))
    ).clip(0.003, 0.05)
    fact["returns"] = fact["gross_revenue"] * return_rate

    fact["net_revenue"] = (fact["gross_revenue"] - fact["discounts"] - fact["returns"]).clip(0.0)

    material_cost = fact["base_unit_cost"] * 0.7 * (1 + 0.0035 * fact["month_index"])
    labor_cost = fact["base_unit_cost"] * 0.3 * (1 + 0.0025 * fact["month_index"])
    fact["cogs_material"] = fact["units_sold"] * material_cost
    fact["cogs_labor"] = fact["units_sold"] * labor_cost

    freight_rate = 0.02 + 0.01 * (fact["region_type"] == "Emerging") + 0.005 * (
        fact["channel_name"] == "Online"
    )
    freight_rate = freight_rate * fact["avg_logistics_multiplier"]
    shock_region = "R04"
    shock_window = (fact["region_id"] == shock_region) & (fact["month_index"].between(12, 15))
    freight_rate = np.where(shock_window, freight_rate * 1.6, freight_rate)
    fact["freight"] = fact["net_revenue"] * freight_rate

    warranty_rate = fact["product_category"].map({"Core": 0.012, "Premium": 0.009, "Low-Margin": 0.018})
    fact["warranty"] = fact["net_revenue"] * warranty_rate

    variable_rate = fact["channel_name"].map(
        {"Direct": 0.03, "Partner": 0.07, "Online": 0.05, "Enterprise": 0.04}
    )
    fact["variable_selling"] = fact["net_revenue"] * variable_rate

    marketing_rate = fact["product_category"].map({"Core": 0.035, "Premium": 0.05, "Low-Margin": 0.02})
    fact["marketing"] = fact["net_revenue"] * marketing_rate

    rnd_rate = fact["product_category"].map({"Core": 0.02, "Premium": 0.03, "Low-Margin": 0.01})
    fact["r_and_d"] = fact["net_revenue"] * rnd_rate

    monthly_net = fact.groupby("month", as_index=False)["net_revenue"].sum().rename(
        columns={"net_revenue": "monthly_net_revenue"}
    )
    overhead_rate = (0.08 + rng.normal(0.0, 0.005, size=len(monthly_net))).clip(0.06, 0.1)
    opex_rate = (0.06 + rng.normal(0.0, 0.004, size=len(monthly_net))).clip(0.045, 0.085)
    monthly_net["overhead_pool"] = monthly_net["monthly_net_revenue"] * overhead_rate
    monthly_net["opex_pool"] = monthly_net["monthly_net_revenue"] * opex_rate

    fact = fact.merge(monthly_net[["month", "monthly_net_revenue", "overhead_pool", "opex_pool"]], on="month")
    share = np.where(fact["monthly_net_revenue"] > 0, fact["net_revenue"] / fact["monthly_net_revenue"], 0.0)
    fact["overhead_allocated"] = fact["overhead_pool"] * share
    fact["opex_allocated"] = fact["opex_pool"] * share

    fact["period_days"] = fact["month"].dt.daysinmonth
    fact["data_source"] = "synthetic_v1"
    fact["load_timestamp"] = pd.Timestamp.utcnow().floor("s")

    fact_out = fact[SCHEMA_COLUMNS].copy()
    return fact_out


def print_summary(fact: pd.DataFrame, dim_region: pd.DataFrame) -> None:
    min_month = fact["month"].min().date()
    max_month = fact["month"].max().date()
    rows = len(fact)

    region_map = dim_region.set_index("region_id")["region_name"].to_dict()
    top_regions = (
        fact.groupby("region_id")["net_revenue"].sum().sort_values(ascending=False).head(3)
    )
    top_regions_named = [f"{region_map.get(rid, rid)}" for rid in top_regions.index]

    total_net = fact["net_revenue"].sum()
    ebitda_like = (
        fact["net_revenue"]
        - fact["cogs_material"]
        - fact["cogs_labor"]
        - fact["freight"]
        - fact["warranty"]
        - fact["variable_selling"]
        - fact["marketing"]
        - fact["r_and_d"]
        - fact["overhead_allocated"]
        - fact["opex_allocated"]
    ).sum()
    ebitda_margin = (ebitda_like / total_net) * 100 if total_net > 0 else 0.0

    print("Synthetic data generation complete")
    print(f"Rows: {rows}")
    print(f"Month range: {min_month} to {max_month}")
    print(f"Top 3 regions by net revenue: {', '.join(top_regions_named)}")
    print(f"Overall EBITDA-like margin: {ebitda_margin:.2f}%")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic margin intelligence datasets.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    today = pd.Timestamp.today().normalize()

    dim_product, dim_region, dim_channel = generate_dimensions(rng, today)
    fact = generate_fact(rng, dim_product, dim_region, dim_channel, today)

    root = Path(__file__).resolve().parents[2]
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)

    dim_product.to_csv(raw_dir / "dim_product.csv", index=False)
    dim_region.to_csv(raw_dir / "dim_region.csv", index=False)
    dim_channel.to_csv(raw_dir / "dim_channel.csv", index=False)
    fact.to_csv(raw_dir / "fact_financial_monthly.csv", index=False)

    fact.to_parquet(processed_dir / "financials_enriched.parquet", index=False, engine="pyarrow")

    print_summary(fact, dim_region)


if __name__ == "__main__":
    main()
