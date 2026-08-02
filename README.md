# Shopify Computer & A.I. Hardware Store Analytics

A PostgreSQL, Python, and Excel operating-analysis case for an **anonymous, synthetic** mid-market computer-hardware merchant using Shopify-style commerce structures. The analysis addresses one question:

> How can the merchant increase sustainable repeat revenue and contribution margin by improving retention, subscription economics, acquisition efficiency, funnel conversion, inventory reliability, and fulfillment performance?

The project analyzes operating improvement that could support future refinancing readiness. It does **not** build a valuation, acquisition model, debt schedule, or refinancing model.

## Executive conclusion

The merchant has a profitable $150.0M revenue base, but its quality of revenue is constrained by weak repeat behavior, rising membership churn, paid-channel economics, unused enterprise inventory reservations, and fulfillment reliability. The highest-priority actions are to repair social checkout/event tracking, reallocate paid spend using contribution-margin CLV, release stale enterprise reservations, and impose quote-routing and renewal ownership.

The combined management scenario produces **$16.19M incremental revenue** and **$2.71M incremental contribution margin**, while reducing modeled fulfillment lead time from **5.78 to 5.32 days**. It also increases warehouse orders and assembly workload by roughly 15%, so the result depends on inventory and capacity management. It is not a free-growth assumption.

## Actual findings from the fixed-seed build

1. **Revenue mix calibrates to 55% consumer, 25% SMB, and 20% large enterprise.** The 100,000 orders generate $150.0M revenue, $28.8M gross margin (19.2%), and $19.67M contribution margin (13.1%).
2. **Consumer repeat purchasing is weak.** Only 33.7% of purchasing customers place more than one observed order. The RFM Champions group contributes $9.00M of contribution margin, while Hibernating and At-risk groups contain 9,152 customers with much lower CM CLV.
3. **Paid Social has severe leakage.** Session conversion is 14.8%, versus 58.5% Direct and 60.0% Email; checkout completion is 70.0%, versus roughly 84.7% for Direct/Email.
4. **Paid acquisition is not contribution-accretive at current quality.** First-touch Paid Search customers have 19.6% repeat and about $344 CM CLV before $421 CAC; Paid Social has 9.1% repeat and about $195 CM CLV before $970 CAC.
5. **Affiliate volume masks weak contribution economics.** Affiliate first-touch customers average about $5.7K revenue CLV, but commission and acquisition spend drive contribution after spend to approximately negative $415 per customer.
6. **Membership churn is worsening.** Observed churn rises from 23.7% for pre-acquisition starts to 37.6% post-acquisition; Plus and Pro show 31.0% and 29.2% overall churn, respectively.
7. **Enterprise recurring and sales execution are weak.** Eligible contract renewal is about 22% to 23% by tier. Only 28.6% of 3,500 qualified opportunities reach won, and the average won sales cycle is 84.2 days.
8. **Enterprise reservations tie up constrained stock.** GPU, Advanced Workstation, RAM, and Server reservations leave tens of thousands of unused reserved units; unused rates are roughly 61% to 62% in those constrained categories.
9. **Fulfillment is linked to later retention.** Overall on-time performance is 82.7%. Customers whose first order is on time repeat at 37.6%, versus 21.7% after a delayed first order. The 15.8-point difference is an association, not a causal estimate.
10. **Revenue is concentrated in lower-margin constrained systems.** Advanced Workstations and Servers generate about $100.1M combined revenue; GPUs carry a 12.3% item gross-margin rate.
11. **Reporting discipline needs repair.** The source-style data includes 30,944 sessions without campaign attribution, 7,624 without channel attribution, 1,462 duplicate/conflicting email records, and 1,663 session/order reconciliation conflicts.

## Scenario results

| Scenario | Incremental revenue | Incremental contribution margin | Lead time (days) |
|---|---:|---:|---:|
| Improve funnel conversion | $10.29M | $1.49M | 5.75 |
| Reallocate acquisition spending | $2.08M | $0.30M | 5.78 |
| Improve repeat purchasing | $1.19M | $0.17M | 5.80 |
| Improve recurring retention | $1.94M | $0.78M | 5.78 |
| Reduce stockouts and delays | $4.24M | $0.57M | 5.23 |
| Combined management scenario | **$16.19M** | **$2.71M** | **5.32** |

The Excel model exposes each assumption, maximum realistic range, and an 82% combined diminishing-return factor. Outputs include customer acquisition, consumer/enterprise orders, membership enrollment, contract renewals, revenue, margin, CM CLV, inventory demand, warehouse workload, assembly workload, and lead time.

## Recommended operating roadmap

- **10 days:** repair social checkout/event tracking; release stale enterprise inventory reservations.
- **30 days:** add delayed-order recovery; reallocate paid spend using CM CLV; impose qualified-to-quote routing SLAs.
- **90 days:** redesign membership onboarding/save offers; assign enterprise renewal ownership; rebalance consumer and enterprise inventory pools.
- **12 months:** establish governed identity/attribution; expand constrained-system assembly capacity only after demand and reservation policy are fixed.

Recommendation scores use editable weights: revenue 15%, contribution margin 25%, implementation ease 10%, time to impact 10%, data confidence 15%, dependency readiness 10%, and refinancing relevance 15%.

## Architecture

```mermaid
flowchart LR
  A["Aggregate external calibration\nPC catalog, clickstream, retail workbook"] --> B["Fixed-seed Python generator\nSynthetic records only"]
  B --> C["Operational PostgreSQL\n34 normalized tables"]
  C --> D["Quality views and tests"]
  C --> E["Analytics layer\n17 dimensions/facts + 2 views"]
  E --> F["24 analytical SQL queries"]
  F --> G["19 management exports"]
  G --> H["17-sheet executive workbook\nFormula-driven scenarios and checks"]
  H --> I["Documentation and validation"]
```

The physical database contains 34 operational tables and 17 analytical tables. Three quality views and two analytical views support identity, attribution, matching, order economics, and order sequencing. See [the ERD](docs/erd.md) and [data dictionary](docs/data_dictionary.md).

## Dataset disclosure and external files

All merchant records are synthetic. The fixed seed is `314159`; the order window is 2024-07-01 through 2026-06-30, with acquisition on 2025-07-01. Supporting sessions may begin shortly before the first in-window order, while fulfillment and support activity may resolve after the final order date.

User-provided downloads were used only for non-identifying calibration:

- 66,778 PC-parts rows: aggregate catalog fields and price bands.
- 2,756,101 clickstream events: aggregate event vocabulary and proportions.
- Online Retail II: cohort and repeat-purchase methodology reference.
- Shopify inventory template: field-name mapping only; its two unrelated sample products were excluded.

No visitor IDs, customer IDs, invoices, transactions, or raw product records from those files were imported. Details are in [reference data usage](docs/reference_data_usage.md).

## Analytical query inventory

The 24 queries are organized into eight workstreams:

- Revenue and unit economics: segment/period performance, monthly mix, historical and CM CLV.
- Retention and RFM: cohort matrix, time to second order, decision-linked RFM.
- Product: product/category economics, cross-sell pairs, constrained demand.
- Consumer funnel: channel funnel, device leakage, CM-adjusted channel efficiency.
- Enterprise: opportunity conversion, quote acceptance, portal versus quote economics.
- Recurring revenue: membership churn/value, contract renewal/tier performance.
- Operations: stockout risk, unused reservations, lead-time percentiles, fulfillment/retention association.
- Scenarios: operating baselines and weighted recommendation evidence.

The SQL uses joins, CTEs, windows, subqueries, conditional aggregation, date arithmetic, cohort logic, `ntile`, `row_number`, `lag`, `percentile_cont`, views, indexes, and automated assertions.

## Repository map

```text
docs/                     scope, methodology, assumptions, ERD, dictionary, scaling
src/generate_data/        calibration and fixed-seed synthetic generator
src/load_data/            PostgreSQL loader
src/validation/           reconciliation and export harness
sql/                      setup, schema, load, quality, analytics, 24 queries
data/samples/             compact synthetic samples
tests/python/             generator and mix tests
tests/sql/                PostgreSQL integrity assertions
outputs/                  executive workbook and generated output directories
```

## Reproduction

### 1. Python environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

`data/processed/reference_calibration.json` preserves the aggregate calibration. If the four reference downloads are present in `~/Downloads`, refresh it with:

```powershell
python src/generate_data/calibrate_reference_data.py
```

### 2. Generate and validate data

```powershell
python src/generate_data/generate.py --seed 314159 --customers 30000 --orders 100000 --products 180
python src/validation/validate.py
python -m unittest discover -s tests/python -p "test_*.py" -v
```

### 3. Build PostgreSQL from empty

Local PostgreSQL 18:

```powershell
$env:POSTGRES_PASSWORD = Read-Host 'Local PostgreSQL password'
powershell -ExecutionPolicy Bypass -File scripts/rebuild_postgres.ps1
psql -U merchant -d merchant_analytics -f tests/sql/001_assertions.sql
```

Docker:

```powershell
Copy-Item .env.example .env
# Set POSTGRES_PASSWORD in .env before starting the container.
docker compose up -d
docker compose exec -T postgres psql -U merchant -d merchant_analytics -f sql/00_database_setup/001_setup.sql
docker compose exec -T postgres psql -U merchant -d merchant_analytics -f sql/01_operational_schema/001_schema.sql
docker compose exec -T postgres psql -U merchant -d merchant_analytics -f sql/02_seed_and_load/001_copy.sql
docker compose exec -T postgres psql -U merchant -d merchant_analytics -f sql/03_data_quality/001_quality_checks.sql
docker compose exec -T postgres psql -U merchant -d merchant_analytics -f sql/04_analytics_schema/001_star_schema.sql
```

Run the analytical files in folders `05` through `12` with `ON_ERROR_STOP=1`.

### 4. Explore the Excel output

The workbook in `outputs/executive_workbook.xlsx` contains visible sources, formulas, assumptions, scenarios, and validation checks. The underlying data and SQL workflow can be reproduced using the steps above. Automated workbook regeneration is not included.

## Validation status

- Empty PostgreSQL 18 database rebuilt successfully.
- 2,175,318 operational rows loaded across 34 tables.
- All 24 analytical queries completed with stop-on-error.
- 10 KPI/data reconciliations passed.
- Three Python tests and the PostgreSQL assertion suite passed.
- The 17-sheet workbook rendered successfully; formula-error scan returned zero matches.
- SQL, Excel, and README headline metrics reconcile.

## Limitations

This is calibrated synthetic evidence, not causal inference or a production Shopify implementation. Refunds, returns, taxes, currency, supplier/procurement, financial statements, predictive CLV, and valuation are out of scope. Contract renewal is represented through successor terms; inventory is current-position plus movements rather than a fully reconstructed daily ledger. Scenario responses are bounded driver cases, not forecasts. See [known limitations](docs/known_limitations.md) and [validation results](docs/validation.md).
