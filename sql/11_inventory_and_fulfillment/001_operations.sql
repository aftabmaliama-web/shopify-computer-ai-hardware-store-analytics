-- Q19: Stockout-risk score by constrained product.
SELECT p.category_name,p.product_name,
       sum(i.consumer_on_hand) AS consumer_available,sum(i.enterprise_on_hand) AS enterprise_available,
       sum(i.reserved_quantity) AS reserved,
       sum(CASE WHEN i.consumer_on_hand<=i.reorder_point THEN 1 ELSE 0 END) AS warehouses_below_reorder
FROM operational.inventory i JOIN analytics.dim_product p USING(product_id)
WHERE p.is_constrained GROUP BY 1,2 ORDER BY warehouses_below_reorder DESC,reserved DESC;

-- Q20: Unused reservation burden.
SELECT p.category_name,count(*) AS reservations,sum(r.quantity) AS reserved_units,
       sum(r.quantity-r.used_quantity) AS unused_units,
       sum(r.quantity-r.used_quantity)::numeric/NULLIF(sum(r.quantity),0) AS unused_rate
FROM operational.inventory_reservations r JOIN analytics.dim_product p USING(product_id)
GROUP BY 1 ORDER BY unused_units DESC;

-- Q21: Fulfillment reliability and lead time.
SELECT CASE WHEN order_date<DATE '2025-07-01' THEN 'pre' ELSE 'post' END AS period,segment,
       count(*) AS orders,avg((fulfilled_on_time)::int) AS on_time_rate,
       avg(EXTRACT(epoch FROM delivered_at-order_date)/86400.0) AS avg_lead_days,
       percentile_cont(.9) WITHIN GROUP(ORDER BY EXTRACT(epoch FROM delivered_at-order_date)/86400.0) AS p90_lead_days
FROM analytics.fact_fulfillment GROUP BY 1,2 ORDER BY 1,2;

-- Q22: Delayed fulfillment and later retention association.
WITH ranked AS (
 SELECT o.customer_id,o.order_id,
        row_number() OVER(PARTITION BY o.customer_id ORDER BY o.order_date,o.order_id) AS order_number,
        count(*) OVER(PARTITION BY o.customer_id) AS customer_orders
 FROM analytics.fact_orders o WHERE o.segment='consumer'
)
SELECT f.fulfilled_on_time,count(*) AS customers,
       avg((r.customer_orders>1)::int) AS later_repeat_rate
FROM ranked r JOIN analytics.fact_fulfillment f USING(order_id)
WHERE r.order_number=1 GROUP BY f.fulfilled_on_time;
