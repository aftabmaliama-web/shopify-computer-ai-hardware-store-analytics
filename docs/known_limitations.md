# Known limitations

1. **Synthetic by design.** The merchant, identities, transactions, contracts, inventory, and operating outcomes are generated. External downloads contribute only aggregate calibration and methodological reference.
2. **Embedded relationships are not causal estimates.** Paid-channel quality, reservations, delays, churn, and progression issues were parameterized so SQL can reveal them. Fulfillment/retention differences are associations.
3. **Exact calibration targets.** $150M total revenue and 55%/25%/20% segment mix are intentionally precise and should not be presented as organic real-world outcomes.
4. **Historical CLV only.** Revenue CLV and CM CLV are observed cumulative values over 24 months; no survival model or discounted forward prediction is included.
5. **Censoring remains relevant.** The generator makes rising membership churn observable, but recent cohorts still have shorter exposure than older cohorts.
6. **Simplified enterprise renewal.** Renewals use successor contract lineage; amendments, partial renewals, seat/system quantities, and multi-year negotiations are excluded.
7. **Inventory is simplified.** Current positions, reservations, and movements support allocation analysis, but there is no fully reconstructed daily inventory fact or procurement/supplier lead-time model.
8. **No returns or refunds.** Returns/refunds are out of scope; protection-plan expected cost is simplified.
9. **No complete financial statements.** Unit economics stop at contribution margin. Taxes, depreciation, working capital, cash flow, debt, valuation, and refinancing calculations are excluded.
10. **Scenario cases are bounded driver models.** They use observed baselines, eligible populations, caps, capacity measures, and an 82% overlap factor, but they are not forecasts or optimized operating plans.
11. **Workbook refresh workflow.** The Excel workbook is included as an auditable reporting artifact, but automated workbook regeneration is not included.
12. **Scale claim is limited.** The project successfully loads about 2.2M operational rows. It is designed conceptually for larger scale but was not benchmarked at enterprise volume.
