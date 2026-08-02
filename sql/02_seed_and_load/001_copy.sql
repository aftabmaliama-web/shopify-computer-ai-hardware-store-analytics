\set ON_ERROR_STOP on
BEGIN;
SET CONSTRAINTS ALL DEFERRED;
\copy operational.acquisition_channels FROM 'data/generated/acquisition_channels.csv' CSV HEADER
\copy operational.product_categories FROM 'data/generated/product_categories.csv' CSV HEADER
\copy operational.products FROM 'data/generated/products.csv' CSV HEADER
\copy operational.product_compatibility FROM 'data/generated/product_compatibility.csv' CSV HEADER
\copy operational.system_configurations FROM 'data/generated/system_configurations.csv' CSV HEADER
\copy operational.system_configuration_components FROM 'data/generated/system_configuration_components.csv' CSV HEADER
\copy operational.enterprise_accounts FROM 'data/generated/enterprise_accounts.csv' CSV HEADER
\copy operational.customers FROM 'data/generated/customers.csv' CSV HEADER
\copy operational.consumer_profiles FROM 'data/generated/consumer_profiles.csv' CSV HEADER
\copy operational.enterprise_contacts(contact_id,enterprise_account_id,customer_id,role_title,authorized_buyer) FROM 'data/generated/enterprise_contacts.csv' CSV HEADER
\copy operational.customer_addresses FROM 'data/generated/customer_addresses.csv' CSV HEADER
\copy operational.warehouses FROM 'data/generated/warehouses.csv' CSV HEADER
\copy operational.inventory FROM 'data/generated/inventory.csv' CSV HEADER
\copy operational.marketing_spend FROM 'data/generated/marketing_spend.csv' CSV HEADER
\copy operational.website_sessions FROM 'data/generated/website_sessions.csv' CSV HEADER
\copy operational.orders FROM 'data/generated/orders.csv' CSV HEADER
\copy operational.funnel_events FROM 'data/generated/funnel_events.csv' CSV HEADER
\copy operational.order_items FROM 'data/generated/order_items.csv' CSV HEADER
\copy operational.payments FROM 'data/generated/payments.csv' CSV HEADER
\copy operational.membership_plans FROM 'data/generated/membership_plans.csv' CSV HEADER
\copy operational.consumer_memberships FROM 'data/generated/consumer_memberships.csv' CSV HEADER
\copy operational.membership_billing_events FROM 'data/generated/membership_billing_events.csv' CSV HEADER
\copy operational.protection_plans FROM 'data/generated/protection_plans.csv' CSV HEADER
\copy operational.contract_tiers FROM 'data/generated/contract_tiers.csv' CSV HEADER
\copy operational.enterprise_contracts FROM 'data/generated/enterprise_contracts.csv' CSV HEADER
\copy operational.contract_entitlements FROM 'data/generated/contract_entitlements.csv' CSV HEADER
\copy operational.enterprise_opportunities FROM 'data/generated/enterprise_opportunities.csv' CSV HEADER
\copy operational.quotes FROM 'data/generated/quotes.csv' CSV HEADER
\copy operational.quote_items FROM 'data/generated/quote_items.csv' CSV HEADER
\copy operational.inventory_reservations(reservation_id,enterprise_account_id,product_id,warehouse_id,reserved_at,expires_at,quantity,used_quantity,status) FROM 'data/generated/inventory_reservations.csv' CSV HEADER
\copy operational.inventory_movements FROM 'data/generated/inventory_movements.csv' CSV HEADER
\copy operational.fulfillment_records FROM 'data/generated/fulfillment_records.csv' CSV HEADER
\copy operational.shipments FROM 'data/generated/shipments.csv' CSV HEADER
\copy operational.support_events FROM 'data/generated/support_events.csv' CSV HEADER
COMMIT;
