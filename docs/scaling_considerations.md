# Scaling considerations

- CSV loading uses PostgreSQL `COPY`; production loads should stage files and merge incrementally.
- Fact tables are indexed on dates and foreign keys. At larger scale, partition orders, events, inventory snapshots, and spend by month.
- Funnel events are the fastest-growing table; use append-only storage, event-date partitioning, and a stable identity map.
- Daily inventory facts can be compressed or retained at product/warehouse/day only where business activity exists.
- Materialized views are appropriate for monthly cohorts, RFM, and CLV once refresh SLAs are defined.
- Prefer windowed order sequencing to correlated retention subqueries. On the 100,000-order build, replacing a repeated `EXISTS` scan with one partitioned pass removed the dominant analytical bottleneck.
- The data model supports larger implementations in principle, but this version has not been benchmarked at enterprise-scale volume.
