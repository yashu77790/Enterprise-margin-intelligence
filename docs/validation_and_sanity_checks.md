# Validation and Sanity Checks

## Data Validation Rules
- Required keys and fields must be present for every record.
- Month values must be valid month-start dates.
- Net revenue must be non-negative.

## Margin Sanity Bounds
- Margin percentages are capped at a minimum of -100% to prevent invalid ratios.
- Division-by-zero is explicitly handled to avoid spurious values.

## Consistency Checks
- Net revenue equals gross revenue minus discounts and returns.
- Overhead and opex allocations sum to the monthly pools by construction.
- Cost components are non-negative and consistent with unit and pricing levels.

```mermaid
flowchart TB
    A[Ingested Data] --> B[Field Presence Checks]
    B --> C[Revenue Consistency Checks]
    C --> D[Cost Non-Negativity Checks]
    D --> E[Margin Bounds Checks]
    E --> F[Analytics Ready]
```

## Reliability for Decision Support
The system is reliable for decision support because its logic is deterministic, transparent, and repeatable. Outputs are designed to inform discussion and prioritization, not replace formal financial reporting.
