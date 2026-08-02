CREATE TABLE analytics.dim_date AS
SELECT d::date AS date_key, EXTRACT(year FROM d)::smallint AS year, EXTRACT(month FROM d)::smallint AS month,
       date_trunc('month', d)::date AS month_start,
       CASE WHEN d::date < DATE '2025-07-01' THEN 'pre_acquisition' ELSE 'post_acquisition' END AS acquisition_period
FROM generate_series(DATE '2024-07-01', DATE '2026-06-30', INTERVAL '1 day') d;
ALTER TABLE analytics.dim_date ADD PRIMARY KEY(date_key);

CREATE TABLE analytics.dim_customer AS
SELECT customer_id, segment, COALESCE(normalized_email, lower(trim(email))) AS canonical_email,
       created_at::date AS created_date, identity_quality
FROM operational.customers;
ALTER TABLE analytics.dim_customer ADD PRIMARY KEY(customer_id);

CREATE TABLE analytics.dim_enterprise_account AS SELECT * FROM operational.enterprise_accounts;
ALTER TABLE analytics.dim_enterprise_account ADD PRIMARY KEY(enterprise_account_id);
CREATE TABLE analytics.dim_product AS
SELECT p.*, c.category_name, c.category_group, c.margin_band
FROM operational.products p LEFT JOIN operational.product_categories c USING(category_id);
ALTER TABLE analytics.dim_product ADD PRIMARY KEY(product_id);
CREATE TABLE analytics.dim_channel AS SELECT * FROM operational.acquisition_channels;
ALTER TABLE analytics.dim_channel ADD PRIMARY KEY(channel_id);
CREATE TABLE analytics.dim_warehouse AS SELECT * FROM operational.warehouses;
ALTER TABLE analytics.dim_warehouse ADD PRIMARY KEY(warehouse_id);
CREATE TABLE analytics.dim_membership_plan AS SELECT * FROM operational.membership_plans;
ALTER TABLE analytics.dim_membership_plan ADD PRIMARY KEY(membership_plan_id);
CREATE TABLE analytics.dim_contract_tier AS SELECT * FROM operational.contract_tiers;
ALTER TABLE analytics.dim_contract_tier ADD PRIMARY KEY(contract_tier_id);

CREATE TABLE analytics.fact_orders AS
SELECT order_id, customer_id, enterprise_account_id, session_id, order_date::date AS order_date,
       segment, order_method, warehouse_id, product_revenue, product_cost,
       product_revenue-product_cost AS gross_margin, fulfillment_cost, processing_cost,
       support_cost, attributed_marketing_cost, contribution_margin
FROM operational.orders WHERE status='completed';
ALTER TABLE analytics.fact_orders ADD PRIMARY KEY(order_id);
CREATE INDEX idx_fact_orders_date ON analytics.fact_orders(order_date, segment);

CREATE TABLE analytics.fact_order_items AS SELECT * FROM operational.order_items;
ALTER TABLE analytics.fact_order_items ADD PRIMARY KEY(order_item_id);
CREATE TABLE analytics.fact_sessions AS SELECT * FROM operational.website_sessions;
ALTER TABLE analytics.fact_sessions ADD PRIMARY KEY(session_id);
CREATE TABLE analytics.fact_funnel_events AS SELECT * FROM operational.funnel_events;
ALTER TABLE analytics.fact_funnel_events ADD PRIMARY KEY(event_id);
CREATE TABLE analytics.fact_fulfillment AS
SELECT f.*, o.customer_id, o.segment, o.order_date::date AS order_date
FROM operational.fulfillment_records f JOIN operational.orders o USING(order_id);
ALTER TABLE analytics.fact_fulfillment ADD PRIMARY KEY(fulfillment_id);
CREATE TABLE analytics.fact_marketing_spend AS SELECT * FROM operational.marketing_spend;
CREATE TABLE analytics.fact_membership_activity AS
SELECT m.*, p.plan_name, p.annual_price FROM operational.consumer_memberships m JOIN operational.membership_plans p USING(membership_plan_id);
CREATE TABLE analytics.fact_contract_activity AS
SELECT c.*, t.tier_name, t.annual_fee FROM operational.enterprise_contracts c JOIN operational.contract_tiers t USING(contract_tier_id);
CREATE TABLE analytics.fact_enterprise_opportunities AS SELECT * FROM operational.enterprise_opportunities;

CREATE OR REPLACE VIEW analytics.v_order_economics AS
SELECT o.*, o.product_revenue-o.product_cost AS gross_margin,
       CASE WHEN o.product_revenue=0 THEN NULL ELSE o.contribution_margin/o.product_revenue END AS contribution_margin_rate
FROM operational.orders o WHERE status='completed';

CREATE OR REPLACE VIEW analytics.v_customer_order_sequence AS
SELECT customer_id, order_id, order_date, product_revenue, contribution_margin,
       row_number() OVER(PARTITION BY customer_id ORDER BY order_date, order_id) AS order_number,
       lag(order_date) OVER(PARTITION BY customer_id ORDER BY order_date, order_id) AS prior_order_date
FROM operational.orders WHERE status='completed';
