-- Q23: Scenario baseline driver export.
SELECT 'consumer_conversion_rate' AS metric,
       count(DISTINCT session_id) FILTER(WHERE event_name='purchase')::numeric/NULLIF(count(DISTINCT session_id),0) AS value
FROM analytics.fact_funnel_events
UNION ALL SELECT 'on_time_fulfillment_rate',avg(fulfilled_on_time::int) FROM analytics.fact_fulfillment
UNION ALL SELECT 'consumer_repeat_customer_rate',avg((orders>1)::int)
FROM (SELECT customer_id,count(*) AS orders FROM analytics.fact_orders WHERE segment='consumer' GROUP BY customer_id) x
UNION ALL SELECT 'membership_churn_rate',avg((status='churned')::int) FROM analytics.fact_membership_activity;

-- Q24: Recommendation evidence table with transparent scoring inputs.
WITH evidence(action,revenue_impact,cm_impact,difficulty,time_to_impact,data_confidence,dependencies,refinancing_relevance) AS (
 VALUES
 ('Repair social checkout and event tracking',4,4,2,5,4,4,5),
 ('Release stale enterprise inventory reservations',4,5,3,4,4,3,5),
 ('Redesign membership onboarding and save offers',3,4,3,3,4,3,4),
 ('Reallocate paid search toward higher-CM cohorts',3,5,2,4,4,4,5),
 ('Add fulfillment-delay recovery workflow',3,4,2,4,4,4,4),
 ('Redesign enterprise renewal ownership',4,5,4,3,3,2,5)
)
SELECT *, revenue_impact*.15+cm_impact*.25+(6-difficulty)*.10+time_to_impact*.10+
          data_confidence*.15+dependencies*.10+refinancing_relevance*.15 AS weighted_score
FROM evidence ORDER BY weighted_score DESC;
