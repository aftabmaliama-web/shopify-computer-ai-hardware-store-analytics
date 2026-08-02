# Methodology

1. Generate deterministic operational records with a fixed NumPy random seed.
2. Preserve intentionally dirty source fields and create auditable cleaning rules in SQL.
3. Enforce key relationships in PostgreSQL and validate the same relationships locally before load.
4. Build a star schema from cleaned operational records.
5. Run 24 decision-oriented SQL analyses across nine workstreams.
6. Export management tables and a metric manifest.
7. Build a formula-driven executive workbook from those exports.
8. Reconcile SQL/export/workbook/README headline KPIs through explicit checks.

The generator calibrates segment volume, basket size, channel quality, checkout leakage, churn, inventory constraints, and fulfillment delay. It does not attempt to simulate every Shopify field or prove causality. Associations such as delayed fulfillment and lower later retention are presented as prioritization evidence, not causal estimates.
