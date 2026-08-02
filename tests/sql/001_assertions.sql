\set ON_ERROR_STOP on
DO $$
DECLARE
  actual bigint;
  delta numeric;
BEGIN
  SELECT count(*) INTO actual FROM operational.orders;
  IF actual <> 100000 THEN RAISE EXCEPTION 'Expected 100000 orders, found %', actual; END IF;

  SELECT count(*) INTO actual FROM operational.order_items i LEFT JOIN operational.orders o USING(order_id) WHERE o.order_id IS NULL;
  IF actual <> 0 THEN RAISE EXCEPTION 'Found % orphan order items', actual; END IF;

  SELECT abs(sum(contribution_margin)-sum(product_revenue-product_cost-fulfillment_cost-processing_cost-support_cost-attributed_marketing_cost))
  INTO delta FROM operational.orders;
  IF delta > 1 THEN RAISE EXCEPTION 'Contribution margin tie-out failed by %', delta; END IF;

  SELECT count(*) INTO actual FROM operational.funnel_events e LEFT JOIN operational.website_sessions s USING(session_id) WHERE s.session_id IS NULL;
  IF actual <> 0 THEN RAISE EXCEPTION 'Found % orphan funnel events', actual; END IF;

  SELECT count(*) INTO actual FROM operational.enterprise_contracts WHERE end_date <= start_date;
  IF actual <> 0 THEN RAISE EXCEPTION 'Found % invalid contract date ranges', actual; END IF;
END $$;

SELECT 'PASS' AS status, 'PostgreSQL integrity assertions' AS test_suite;
