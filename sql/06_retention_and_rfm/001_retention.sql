-- Q04: Monthly acquisition cohorts and retained-customer matrix.
WITH firsts AS (
  SELECT customer_id, date_trunc('month',min(order_date))::date AS cohort_month
  FROM analytics.fact_orders GROUP BY customer_id
), activity AS (
  SELECT DISTINCT o.customer_id, f.cohort_month, date_trunc('month',o.order_date)::date AS activity_month
  FROM analytics.fact_orders o JOIN firsts f USING(customer_id)
)
SELECT cohort_month,
       ((EXTRACT(year FROM activity_month)-EXTRACT(year FROM cohort_month))*12+
        EXTRACT(month FROM activity_month)-EXTRACT(month FROM cohort_month))::int AS month_number,
       count(DISTINCT customer_id) AS retained_customers
FROM activity GROUP BY 1,2 ORDER BY 1,2;

-- Q05: Repeat rate and time to second purchase.
WITH seq AS (
  SELECT customer_id, segment, order_date,
         row_number() OVER(PARTITION BY customer_id ORDER BY order_date,order_id) AS rn,
         min(order_date) OVER(PARTITION BY customer_id) AS first_order_date,
         count(*) OVER(PARTITION BY customer_id) AS lifetime_orders
  FROM analytics.fact_orders
)
SELECT segment, count(*) FILTER(WHERE rn=1) AS customers,
       avg((lifetime_orders>1)::int) FILTER(WHERE rn=1) AS repeat_customer_rate,
       percentile_cont(.5) WITHIN GROUP(ORDER BY order_date-first_order_date) FILTER(WHERE rn=2) AS median_days_to_second_order
FROM seq GROUP BY segment;

-- Q06: SQL RFM segmentation linked to economics.
WITH base AS (
 SELECT customer_id, max(order_date) AS last_order, count(*) AS frequency,
        sum(product_revenue) AS monetary, sum(contribution_margin) AS cm
 FROM analytics.fact_orders WHERE segment='consumer' GROUP BY customer_id
), scored AS (
 SELECT *, ntile(5) OVER(ORDER BY last_order) AS r, ntile(5) OVER(ORDER BY frequency) AS f,
        ntile(5) OVER(ORDER BY monetary) AS m FROM base
), labeled AS (
 SELECT *, CASE WHEN r>=4 AND f>=4 AND m>=4 THEN 'Champions'
                WHEN r>=3 AND f>=3 THEN 'Loyal'
                WHEN r>=4 AND f<=2 THEN 'New & promising'
                WHEN r<=2 AND f>=3 THEN 'At risk'
                WHEN r<=2 AND f<=2 THEN 'Hibernating' ELSE 'Potential loyalists' END AS rfm_segment
 FROM scored
)
SELECT rfm_segment,count(*) AS customers,sum(monetary) AS revenue,sum(cm) AS contribution_margin,
       avg(frequency) AS orders_per_customer,avg(monetary) AS revenue_clv
FROM labeled GROUP BY rfm_segment ORDER BY contribution_margin DESC;
