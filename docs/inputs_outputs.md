# Inputs and Outputs

## Input Datasets
Raw inputs in `data/raw/`:
- dim_product.csv
- dim_region.csv
- dim_channel.csv
- fact_financial_monthly.csv

Processed input in `data/processed/`:
- financials_enriched.parquet

```mermaid
flowchart LR
    A[dim_product.csv] --> D[financials_enriched.parquet]
    B[dim_region.csv] --> D
    C[dim_channel.csv] --> D
    E[fact_financial_monthly.csv] --> D
```

## Key Fields Used
Core fields include:
- Time and grain: month, product_id, region_id, channel_id
- Revenue: gross_revenue, discounts, returns, net_revenue
- Costs: cogs_material, cogs_labor, freight, warranty, variable_selling, marketing, r_and_d
- Allocations: overhead_allocated, opex_allocated

## Output Artifacts
- Margin leak tables: Lowest-performing product-region combinations in the recent window.
- Attribution tables: Decomposed margin change by driver and mix effect.
- Scenario summaries: Baseline versus scenario margin comparison by segment.

## Decision Enablement
- Margin leak tables highlight where action is most urgent.
- Attribution tables explain why margin is shifting and what levers are driving change.
- Scenario summaries quantify the impact of pricing or cost initiatives before execution.
