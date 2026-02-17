# Data Schema

## Grain
Monthly × Product × Region × Channel.

## Tables

### dim_product

| Column | Type | Description |
| --- | --- | --- |
| product_id | string | Stable product identifier used across systems. |
| product_name | string | Commercial product name. |
| product_family | string | High-level grouping for portfolio analysis. |
| product_line | string | Sub-family used for reporting and planning. |
| lifecycle_stage | string | Lifecycle classification (e.g., launch, growth, mature, sunset). |
| launch_date | date | First commercial availability date. |
| is_active | boolean | Indicates whether the product is currently sold. |

### dim_region

| Column | Type | Description |
| --- | --- | --- |
| region_id | string | Stable region identifier. |
| region_name | string | Region label used in management reporting. |
| country | string | Primary country for the region. |
| geo_group | string | Roll-up grouping (e.g., NA, EMEA, APAC). |
| currency_code | string | Reporting currency for the region. |

### dim_channel

| Column | Type | Description |
| --- | --- | --- |
| channel_id | string | Stable channel identifier. |
| channel_name | string | Channel label used in reporting. |
| channel_type | string | Direct, partner, marketplace, or other classification. |
| is_direct | boolean | Indicates direct vs. indirect channel. |

### fact_financial_monthly

| Column | Type | Description |
| --- | --- | --- |
| month | date | Month start date representing the accounting period. |
| product_id | string | FK to `dim_product`. |
| region_id | string | FK to `dim_region`. |
| channel_id | string | FK to `dim_channel`. |
| units_sold | integer | Quantity sold in the period. |
| list_price | decimal | Standard price per unit for the period. |
| gross_revenue | decimal | Revenue before discounts and returns. |
| discounts | decimal | Total discounts and promotions. |
| returns | decimal | Total returns and credits. |
| net_revenue | decimal | Revenue after discounts and returns. |
| cogs_material | decimal | Material cost of goods sold. |
| cogs_labor | decimal | Direct labor cost of goods sold. |
| freight | decimal | Freight and logistics costs. |
| warranty | decimal | Warranty and service costs. |
| variable_selling | decimal | Variable sales costs (e.g., commissions). |
| marketing | decimal | Marketing spend allocated to the period. |
| r_and_d | decimal | R&D expense allocated to the period. |
| overhead_pool | decimal | Total overhead pool available for allocation. |
| overhead_allocated | decimal | Overhead allocated to this grain. |
| opex_allocated | decimal | Operating expenses allocated to this grain. |
| period_days | integer | Number of days in the accounting period. |
| data_source | string | Source system or extract identifier. |
| load_timestamp | datetime | Ingestion timestamp for auditability. |

## Derived Fields

### Overhead Allocation
`overhead_allocated` and `opex_allocated` are derived by applying a chosen allocation driver to `overhead_pool` and applicable opex pools. Supported drivers include units, net revenue, or standard cost. The allocation method is stored as metadata for transparency and repeatability.

## Metric Definitions

- Net revenue: `gross_revenue - discounts - returns`.
- Avg realized price: `net_revenue / units_sold`.
- Discount rate: `discounts / gross_revenue`.
- Gross margin: `(net_revenue - cogs_material - cogs_labor - freight - warranty) / net_revenue`.
- Contribution margin: `(net_revenue - cogs_material - cogs_labor - freight - warranty - variable_selling - marketing) / net_revenue`.
- EBITDA-like margin: `(net_revenue - cogs_material - cogs_labor - freight - warranty - variable_selling - marketing - r_and_d - overhead_allocated - opex_allocated) / net_revenue`.

Primary decision metric: EBITDA-like margin.
