# Validation results

**Database:** PostgreSQL 18, `merchant_analytics`
**Seed:** 314159
**Status:** PASS

| Validation | Result |
|---|---|
| Database recreated from empty | PASS |
| Operational schema created | 34 tables |
| Operational CSV rows loaded | 2,175,318 |
| Deferred foreign keys committed | PASS |
| Analytics tables materialized | 17 tables |
| Quality/analytics views created | 5 views |
| Analytical SQL executed | 24/24 queries |
| Python tests | 3/3 PASS |
| PostgreSQL assertion suite | PASS |
| KPI/data reconciliation checks | 10/10 PASS |
| Workbook sheets rendered | 17/17 |
| Workbook formula error scan | 0 matches |
| Synthetic disclosure check | PASS |
| Proprietary Shopify-data claim | None |

## Reconciliation checks

- Customer, order, and product counts tie to the generation manifest.
- Order revenue ties to item revenue within $1 tolerance.
- Order product cost ties to item cost within $1 tolerance.
- Contribution margin ties to revenue minus all included variable costs.
- Order/customer, item/order, and event/session relationships have no orphans.
- Scenario baseline revenue ties to the KPI baseline.
- README and workbook headline metrics tie to `analysis_manifest.json` and exported CSVs.

## Data-quality issues intentionally retained

| Issue | Records | Reporting treatment |
|---|---:|---|
| Duplicate/conflicting email | 1,462 | Canonical identity rule; report source issue |
| Missing channel | 7,624 | Exclude from attributed channel ROI denominator |
| Missing campaign | 30,944 | Repair event/UTM governance |
| Invalid/missing category | 4 | Map to Unclassified pending stewardship |
| Orders without session | 9,263 | Expected for quotes and some portal flows |
| Session/order conflict | 1,663 | Reconciliation exception queue |

## Date coverage

| Activity | First timestamp | Last timestamp |
|---|---|---|
| Orders | 2024-07-01 | 2026-06-30 |
| Website sessions | 2024-06-30 | 2026-06-30 |
| Funnel events | 2024-06-30 | 2026-07-01 |
| Fulfillment deliveries | 2024-07-03 | 2026-07-13 |
| Support resolutions | 2024-07-08 | 2026-10-09 |

Order-based analyses use the stated order window. Supporting operational events are retained through completion so lead-time and service outcomes are not artificially truncated.

The Q22 fulfillment-retention query uses one windowed order-sequencing pass rather than repeated correlated scans.
