CREATE OR REPLACE VIEW quality.customer_identity_issues AS
SELECT COALESCE(normalized_email, lower(trim(email))) AS identity_key,
       count(*) AS record_count, count(DISTINCT segment) AS segment_count,
       array_agg(customer_id ORDER BY customer_id) AS customer_ids
FROM operational.customers
WHERE email IS NOT NULL
GROUP BY 1 HAVING count(*) > 1 OR count(DISTINCT segment) > 1;

CREATE OR REPLACE VIEW quality.unattributed_sessions AS
SELECT * FROM operational.website_sessions WHERE channel_id IS NULL OR campaign_id IS NULL;

CREATE OR REPLACE VIEW quality.unmatched_commerce AS
SELECT s.session_id, s.matched_order_id, o.order_id
FROM operational.website_sessions s FULL OUTER JOIN operational.orders o ON o.session_id=s.session_id
WHERE (s.matched_order_id IS NOT NULL AND o.order_id IS NULL)
   OR (o.session_id IS NOT NULL AND s.session_id IS NULL)
   OR (s.matched_order_id IS DISTINCT FROM o.order_id);

-- Cleaning rules: preserve source rows, canonicalize email, map missing categories to
-- 'Unclassified', report unattributed sessions separately, and exclude broken recurring
-- records from renewal denominators until remediated.
