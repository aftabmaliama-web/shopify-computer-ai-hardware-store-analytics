-- Q16: Membership enrollment, churn, and plan economics.
SELECT plan_name,count(*) AS members,count(*) FILTER(WHERE status='churned') AS churned,
       avg((status='churned')::int) AS observed_churn_rate,sum(annual_price) AS annualized_membership_revenue
FROM analytics.fact_membership_activity GROUP BY plan_name;

-- Q17: Membership status and customer purchasing economics.
WITH status AS (
 SELECT customer_id,bool_or(status='active') AS active_member FROM analytics.fact_membership_activity GROUP BY customer_id
)
SELECT COALESCE(s.active_member,false) AS active_member,count(DISTINCT o.customer_id) AS customers,
       count(*) AS orders,avg(o.product_revenue) AS aov,
       sum(o.contribution_margin)/count(DISTINCT o.customer_id) AS cm_clv
FROM analytics.fact_orders o LEFT JOIN status s USING(customer_id) WHERE o.segment='consumer' GROUP BY 1;

-- Q18: Enterprise renewal by contract tier.
SELECT tier_name,count(*) FILTER(WHERE end_date<=DATE '2026-06-30') AS eligible_contracts,
       count(*) FILTER(WHERE renewed_from_contract_id IS NOT NULL) AS renewal_records,
       count(*) FILTER(WHERE renewed_from_contract_id IS NOT NULL)::numeric/
         NULLIF(count(*) FILTER(WHERE end_date<=DATE '2026-06-30'),0) AS observed_renewal_rate,
       sum(annual_fee) AS annualized_contract_revenue
FROM analytics.fact_contract_activity GROUP BY tier_name;
