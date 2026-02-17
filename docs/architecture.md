# Architecture

## Executive Summary
Enterprise Margin Intelligence is organized as a modular analytics system that moves from standardized financial data to explainable margin decisions. The design favors auditability, deterministic logic, and clear separation of responsibilities so leaders can trust results and engineers can extend safely.

## System Overview
```mermaid
flowchart LR
    A[Raw Data
CSV extracts] --> B[Processed Data
Parquet enrichment]
    B --> C[Analytics Layer
Metrics + Diagnostics]
    C --> D[Decision Layer
Attribution + Scenarios]
    D --> E[Executive Dashboard
Streamlit]
```

## Data Flow
Raw → Processed → Analytics → Decision

1. Raw data is stored in `data/raw/` as dimension tables and a monthly fact table at the product-region-channel grain.
2. Processed data is stored in `data/processed/` as `financials_enriched.parquet`, ready for analytics.
3. Analytics computes margin metrics, identifies leaks, and structures cost shares.
4. Decision modules attribute margin changes to drivers and evaluate scenarios.
5. The dashboard summarizes outcomes for CFO, Product, and BizOps reviews.

## Module Responsibilities
```mermaid
flowchart TB
    subgraph Ingestion
        I1[generate_synth_data]
    end
    subgraph Metrics
        M1[margin_metrics]
        M2[diagnostics]
    end
    subgraph Drivers
        D1[attribution]
    end
    subgraph Simulation
        S1[scenarios]
    end
    subgraph Dashboard
        UI[Streamlit app]
    end

    I1 --> M1
    M1 --> M2
    M1 --> D1
    M1 --> S1
    M2 --> UI
    D1 --> UI
    S1 --> UI
```

## Design Principles
- Modularity: Each layer has a single responsibility and minimal coupling.
- Explainability: Every metric and driver is derived from visible accounting logic.
- Decision Focus: Outputs are structured to support pricing, cost, and portfolio actions.
- Extensibility: New drivers or segments can be added without rewriting upstream logic.
