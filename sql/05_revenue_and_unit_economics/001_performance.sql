-- Q01: Segment economics before and after acquisition.
SELECT CASE WHEN order_date < DATE '2025-07-01' THEN 'pre' ELSE 'post' END AS period,
       segment, count(*) AS orders, count(DISTINCT customer_id) AS customers,
       sum(product_revenue) AS revenue, sum(product_revenue-product_cost) AS gross_margin,
       sum(contribution_margin) AS contribution_margin,
       avg(product_revenue) AS average_order_value,
       sum(contribution_margin)/NULLIF(sum(product_revenue),0) AS contribution_margin_rate
FROM analytics.fact_orders GROUP BY 1,2 ORDER BY 1,2;

-- Q02: Monthly operating trend and mix.
WITH monthly AS (
  SELECT date_trunc('month',order_date)::date AS month, segment,
         count(*) AS orders, sum(product_revenue) AS revenue,
         sum(contribution_margin) AS contribution_margin
  FROM analytics.fact_orders GROUP BY 1,2
)
SELECT *, revenue/NULLIF(sum(revenue) OVER(PARTITION BY month),0) AS revenue_mix
FROM monthly ORDER BY month,segment;

-- Q03: Customer-level historical and contribution-margin CLV.
WITH customer_value AS (
  SELECT customer_id, segment, min(order_date) AS first_order_date, max(order_date) AS last_order_date,
         count(*) AS orders, sum(product_revenue) AS revenue_clv, sum(contribution_margin) AS cm_clv
  FROM analytics.fact_orders GROUP BY 1,2
)
SELECT segment, count(*) AS customers, avg(orders) AS orders_per_customer,
       percentile_cont(.5) WITHIN GROUP(ORDER BY revenue_clv) AS median_revenue_clv,
       percentile_cont(.5) WITHIN GROUP(ORDER BY cm_clv) AS median_cm_clv,
       avg(last_order_date-first_order_date) AS average_observed_lifetime_days
FROM customer_value GROUP BY segment;
