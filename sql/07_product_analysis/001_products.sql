-- Q07: Product and category economics.
SELECT p.category_name,p.product_name,sum(i.quantity) AS units,
       sum(i.quantity*i.unit_price) AS revenue,sum(i.quantity*(i.unit_price-i.unit_cost)) AS item_gross_margin,
       sum(i.quantity*(i.unit_price-i.unit_cost))/NULLIF(sum(i.quantity*i.unit_price),0) AS item_gm_rate
FROM analytics.fact_order_items i JOIN analytics.dim_product p USING(product_id)
GROUP BY 1,2 ORDER BY revenue DESC;

-- Q08: Cross-sell pairs and attachment counts.
WITH pairs AS (
 SELECT a.order_id,a.product_id AS product_a,b.product_id AS product_b
 FROM analytics.fact_order_items a JOIN analytics.fact_order_items b
   ON a.order_id=b.order_id AND a.product_id<b.product_id
)
SELECT pa.category_name AS category_a,pb.category_name AS category_b,count(DISTINCT order_id) AS paired_orders
FROM pairs JOIN analytics.dim_product pa ON pa.product_id=product_a
JOIN analytics.dim_product pb ON pb.product_id=product_b
GROUP BY 1,2 ORDER BY paired_orders DESC LIMIT 30;

-- Q09: Constrained-product demand and stock position.
SELECT p.category_name,p.product_name,
       sum(i.quantity) AS units_sold,sum(inv.consumer_on_hand) AS consumer_on_hand,
       sum(inv.enterprise_on_hand) AS enterprise_on_hand,sum(inv.reserved_quantity) AS reserved,
       sum(inv.reserved_quantity)::numeric/NULLIF(sum(inv.enterprise_on_hand),0) AS reservation_intensity
FROM analytics.dim_product p JOIN analytics.fact_order_items i USING(product_id)
JOIN operational.inventory inv USING(product_id)
WHERE p.is_constrained GROUP BY 1,2 ORDER BY units_sold DESC;
