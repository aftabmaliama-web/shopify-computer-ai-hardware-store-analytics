-- Q13: Qualified-to-order enterprise opportunity funnel.
SELECT count(*) AS qualified,
       count(*) FILTER(WHERE quoted_at IS NOT NULL) AS quoted,
       count(*) FILTER(WHERE negotiation_at IS NOT NULL) AS negotiation,
       count(*) FILTER(WHERE won_at IS NOT NULL) AS won,
       avg(won_at-created_at) FILTER(WHERE won_at IS NOT NULL) AS avg_sales_cycle_days,
       sum(estimated_value) FILTER(WHERE won_at IS NOT NULL) AS won_pipeline_value
FROM analytics.fact_enterprise_opportunities;

-- Q14: Quote acceptance and value by account segment.
SELECT a.segment,count(*) AS quotes,count(*) FILTER(WHERE q.quote_status='accepted') AS accepted,
       avg((q.quote_status='accepted')::int) AS acceptance_rate,avg(q.quoted_amount) AS avg_quote_value
FROM operational.quotes q JOIN operational.enterprise_opportunities o USING(opportunity_id)
JOIN operational.enterprise_accounts a USING(enterprise_account_id) GROUP BY 1;

-- Q15: Portal versus quote purchasing economics.
SELECT segment,order_method,count(*) AS orders,count(DISTINCT enterprise_account_id) AS accounts,
       avg(product_revenue) AS aov,sum(product_revenue) AS revenue,
       sum(contribution_margin)/NULLIF(sum(product_revenue),0) AS cm_rate
FROM analytics.fact_orders WHERE segment<>'consumer' GROUP BY 1,2 ORDER BY 1,2;
