# Code Explanation

The codebase is organized to separate ingestion, analytics, driver attribution, simulation, and presentation. This separation keeps responsibilities clear and avoids cross-layer coupling that can introduce silent logic drift.

The ingestion layer produces standardized, schema-consistent inputs and a processed parquet output that is stable for downstream analytics. The metrics layer computes margin dollars and margin percentages using deterministic accounting logic and provides diagnostics to surface leaks and trends.

The drivers layer is dedicated to attribution. It compares base and recent periods and decomposes margin change into pricing, discounting, cost, and overhead effects with a transparent mix residual. The simulation layer applies scenario changes to cost and pricing levers and recomputes margins to support directional decision modeling.

The dashboard layer consumes analytics outputs and presents them in executive-friendly views. It does not create metrics or modify data, which keeps analytical logic centralized and auditable.

A safe extension pattern is to add new logic within a single layer, preserve existing field definitions, and ensure any new metrics are consistent with the schema and margin formulas. Avoid placing data transformation logic inside presentation code to maintain traceability.

Conceptual layout:
Ingestion → Metrics → Drivers/Simulation → Dashboard
