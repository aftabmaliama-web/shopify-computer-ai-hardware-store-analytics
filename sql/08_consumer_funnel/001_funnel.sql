-- Q10: Channel funnel conversion and leakage.
WITH stages AS (
 SELECT s.channel_id,count(DISTINCT s.session_id) AS sessions,
        count(DISTINCT e.session_id) FILTER(WHERE e.event_name='product_view') AS views,
        count(DISTINCT e.session_id) FILTER(WHERE e.event_name='add_to_cart') AS carts,
        count(DISTINCT e.session_id) FILTER(WHERE e.event_name='checkout_start') AS checkouts,
        count(DISTINCT e.session_id) FILTER(WHERE e.event_name='purchase') AS purchases
 FROM analytics.fact_sessions s LEFT JOIN analytics.fact_funnel_events e USING(session_id) GROUP BY s.channel_id
)
SELECT c.channel_name,stages.*,
       purchases::numeric/NULLIF(sessions,0) AS session_conversion,
       purchases::numeric/NULLIF(checkouts,0) AS checkout_completion
FROM stages LEFT JOIN analytics.dim_channel c USING(channel_id) ORDER BY session_conversion;

-- Q11: Device-level checkout leakage.
SELECT s.device_type,count(DISTINCT s.session_id) FILTER(WHERE e.event_name='checkout_start') AS checkouts,
       count(DISTINCT s.session_id) FILTER(WHERE e.event_name='purchase') AS purchases,
       1-count(DISTINCT s.session_id) FILTER(WHERE e.event_name='purchase')::numeric/
         NULLIF(count(DISTINCT s.session_id) FILTER(WHERE e.event_name='checkout_start'),0) AS checkout_abandonment
FROM analytics.fact_sessions s JOIN analytics.fact_funnel_events e USING(session_id) GROUP BY 1;

-- Q12: Contribution-margin-adjusted channel performance.
WITH acquired AS (
 SELECT o.customer_id,s.channel_id,min(o.order_date) AS first_order_date,
        sum(o.product_revenue) AS revenue,sum(o.contribution_margin) AS contribution_margin
 FROM analytics.fact_orders o JOIN analytics.fact_sessions s ON s.session_id=o.session_id
 GROUP BY 1,2
), spend AS (
 SELECT channel_id,sum(spend_amount) AS spend FROM analytics.fact_marketing_spend GROUP BY 1
)
SELECT c.channel_name,count(DISTINCT a.customer_id) AS acquired_customers,
       s.spend/NULLIF(count(DISTINCT a.customer_id),0) AS cac,
       sum(a.revenue)/count(DISTINCT a.customer_id) AS revenue_clv,
       sum(a.contribution_margin)/count(DISTINCT a.customer_id) AS cm_clv,
       sum(a.contribution_margin)-s.spend AS net_cm_after_channel_spend
FROM acquired a JOIN spend s USING(channel_id) JOIN analytics.dim_channel c USING(channel_id)
GROUP BY c.channel_name,s.spend ORDER BY net_cm_after_channel_spend DESC;
