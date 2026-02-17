# Assumptions and Limitations

## Synthetic Data Usage
This repository uses synthetic data to demonstrate system capabilities without exposing proprietary or sensitive information. The data is numerically plausible but does not represent real business performance.

## Cost Allocation Assumptions
Overhead and opex are allocated proportionally to net revenue. This supports consistent comparisons but may differ from enterprise allocation policies.

## Attribution Limitations
Attribution is heuristic and does not fully model interaction effects. The mix_effect residual captures unassigned variance to prevent over-interpretation.

## Scenario Scope
Scenarios are directional. They are intended for planning discussions, not prediction or automated optimization.

## Not Intended For
The system should not be used for statutory reporting, compliance submissions, compensation decisions, or production-grade forecasting without additional controls and validation.

```mermaid
flowchart LR
    A[Directionally Useful] --> B[Planning and Tradeoffs]
    C[Not Intended] --> D[Statutory Reporting or Optimization]
```
