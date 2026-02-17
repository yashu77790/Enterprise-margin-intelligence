# Algorithms Used

## Margin Calculation Logic
The system uses deterministic accounting relationships aligned to the schema. Key metrics:
- Net revenue = gross_revenue - discounts - returns.
- Gross margin % = (net_revenue - cogs_material - cogs_labor - freight - warranty) / net_revenue.
- Contribution margin % = (net_revenue - cogs_material - cogs_labor - freight - warranty - variable_selling - marketing) / net_revenue.
- EBITDA-like margin % = (net_revenue - cogs_material - cogs_labor - freight - warranty - variable_selling - marketing - r_and_d - overhead_allocated - opex_allocated) / net_revenue.

## Cost Attribution Methodology
Attribution is heuristic and explainable. It compares a base period to a recent period and decomposes the change in EBITDA-like margin % into visible driver shifts. Drivers include:
- Price change (avg realized price)
- Discount rate change
- COGS inflation (material + labor)
- Logistics (freight)
- Marketing
- Support (warranty + variable selling + R&D)
- Overhead (overhead + opex allocations)

Any residual is labeled mix_effect to surface interactions or shifts not captured by a single driver. This preserves transparency and avoids false precision.

```mermaid
flowchart LR
    A[Base Period Metrics] --> C[Driver Deltas]
    B[Recent Period Metrics] --> C
    C --> D[Attributed Margin Change]
    D --> E[Residual = Mix Effect]
```

## Scenario Simulation Mechanics
Scenarios apply percentage changes to cost and pricing levers, recompute revenue and costs, then recalculate margins. This supports directional decision-making rather than prediction or optimization.

```mermaid
flowchart LR
    X[Baseline Financials] --> Y[Apply Scenario Levers]
    Y --> Z[Recompute Revenue + Costs]
    Z --> AA[Recompute Margin Metrics]
    AA --> AB[Scenario Summary]
```

## Why Black-Box ML Is Avoided in MVP
The MVP prioritizes explainability and auditability. Black-box models can obscure driver logic and complicate executive trust. Deterministic methods provide sufficient insight for early margin diagnostics and planning.
