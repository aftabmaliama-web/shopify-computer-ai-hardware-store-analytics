CREATE TABLE operational.acquisition_channels (
  channel_id smallint PRIMARY KEY, channel_name text NOT NULL UNIQUE,
  channel_group text NOT NULL CHECK (channel_group IN ('paid','owned','earned','direct'))
);
CREATE TABLE operational.product_categories (
  category_id smallint PRIMARY KEY, category_name text NOT NULL UNIQUE,
  category_group text NOT NULL, margin_band text NOT NULL
);
CREATE TABLE operational.products (
  product_id integer PRIMARY KEY, sku text NOT NULL UNIQUE, product_name text NOT NULL,
  category_id smallint REFERENCES operational.product_categories,
  list_price numeric(12,2) NOT NULL CHECK (list_price > 0), unit_cost numeric(12,2) NOT NULL CHECK (unit_cost >= 0),
  is_configurable boolean NOT NULL, is_constrained boolean NOT NULL, active boolean NOT NULL DEFAULT true,
  socket_type text, memory_type text, wattage integer, form_factor text
);
CREATE TABLE operational.product_compatibility (
  product_id integer REFERENCES operational.products, compatible_product_id integer REFERENCES operational.products,
  rule_type text NOT NULL, PRIMARY KEY(product_id, compatible_product_id, rule_type), CHECK(product_id <> compatible_product_id)
);
CREATE TABLE operational.system_configurations (
  configuration_id integer PRIMARY KEY, configuration_name text NOT NULL UNIQUE,
  segment text NOT NULL CHECK(segment IN ('consumer','smb','large_enterprise')), base_product_id integer REFERENCES operational.products
);
CREATE TABLE operational.system_configuration_components (
  configuration_id integer REFERENCES operational.system_configurations,
  component_product_id integer REFERENCES operational.products, component_role text NOT NULL, quantity smallint NOT NULL CHECK(quantity > 0),
  PRIMARY KEY(configuration_id, component_role)
);
CREATE TABLE operational.enterprise_accounts (
  enterprise_account_id integer PRIMARY KEY, account_name text NOT NULL, segment text NOT NULL CHECK(segment IN ('smb','large_enterprise')),
  industry text NOT NULL, approved_credit_limit numeric(14,2) NOT NULL, portal_enabled boolean NOT NULL
);
CREATE TABLE operational.customers (
  customer_id integer PRIMARY KEY, enterprise_account_id integer REFERENCES operational.enterprise_accounts,
  segment text NOT NULL CHECK(segment IN ('consumer','smb','large_enterprise')), email text, normalized_email text,
  first_name text, last_name text, created_at timestamp NOT NULL, identity_quality text NOT NULL,
  CHECK ((segment='consumer' AND enterprise_account_id IS NULL) OR (segment<>'consumer' AND enterprise_account_id IS NOT NULL))
);
CREATE TABLE operational.consumer_profiles (
  customer_id integer PRIMARY KEY REFERENCES operational.customers, preferred_platform text, gamer_flag boolean NOT NULL,
  creator_flag boolean NOT NULL, diy_builder_flag boolean NOT NULL
);
CREATE TABLE operational.enterprise_contacts (
  contact_id integer PRIMARY KEY, enterprise_account_id integer NOT NULL REFERENCES operational.enterprise_accounts,
  customer_id integer NOT NULL REFERENCES operational.customers, role_title text NOT NULL, authorized_buyer boolean NOT NULL,
  UNIQUE(enterprise_account_id, customer_id)
);
CREATE TABLE operational.customer_addresses (
  address_id integer PRIMARY KEY, customer_id integer NOT NULL REFERENCES operational.customers,
  address_type text NOT NULL CHECK(address_type IN ('billing','shipping')), city text NOT NULL, state_code char(2) NOT NULL,
  postal_code text NOT NULL, country_code char(2) NOT NULL DEFAULT 'US'
);
CREATE TABLE operational.warehouses (
  warehouse_id smallint PRIMARY KEY, warehouse_name text NOT NULL UNIQUE, region text NOT NULL,
  daily_order_capacity integer NOT NULL CHECK(daily_order_capacity > 0), daily_assembly_capacity integer NOT NULL CHECK(daily_assembly_capacity >= 0)
);
CREATE TABLE operational.inventory (
  warehouse_id smallint REFERENCES operational.warehouses, product_id integer REFERENCES operational.products,
  consumer_on_hand integer NOT NULL CHECK(consumer_on_hand >= 0), enterprise_on_hand integer NOT NULL CHECK(enterprise_on_hand >= 0),
  reserved_quantity integer NOT NULL CHECK(reserved_quantity >= 0), reorder_point integer NOT NULL CHECK(reorder_point >= 0),
  PRIMARY KEY(warehouse_id, product_id)
);
CREATE TABLE operational.marketing_spend (
  spend_month date NOT NULL, channel_id smallint REFERENCES operational.acquisition_channels,
  spend_amount numeric(14,2) NOT NULL CHECK(spend_amount >= 0), impressions bigint NOT NULL CHECK(impressions >= 0), clicks integer NOT NULL CHECK(clicks >= 0),
  PRIMARY KEY(spend_month, channel_id)
);
CREATE TABLE operational.website_sessions (
  session_id bigint PRIMARY KEY, customer_id integer REFERENCES operational.customers,
  channel_id smallint REFERENCES operational.acquisition_channels, campaign_id text, started_at timestamp NOT NULL,
  device_type text NOT NULL CHECK(device_type IN ('desktop','mobile','tablet')), segment text NOT NULL,
  matched_order_id bigint, attribution_quality text NOT NULL
);
CREATE TABLE operational.funnel_events (
  event_id bigint PRIMARY KEY, session_id bigint NOT NULL REFERENCES operational.website_sessions,
  event_at timestamp NOT NULL, event_name text NOT NULL CHECK(event_name IN ('exposure','click','session_start','product_view','add_to_cart','checkout_start','purchase','membership_enrollment')),
  product_id integer REFERENCES operational.products, event_metadata jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE TABLE operational.orders (
  order_id bigint PRIMARY KEY, customer_id integer NOT NULL REFERENCES operational.customers,
  enterprise_account_id integer REFERENCES operational.enterprise_accounts, session_id bigint REFERENCES operational.website_sessions,
  order_date timestamp NOT NULL, segment text NOT NULL CHECK(segment IN ('consumer','smb','large_enterprise')),
  order_method text NOT NULL CHECK(order_method IN ('checkout','portal','quote')),
  warehouse_id smallint NOT NULL REFERENCES operational.warehouses, status text NOT NULL,
  product_revenue numeric(14,2) NOT NULL, product_cost numeric(14,2) NOT NULL,
  fulfillment_cost numeric(12,2) NOT NULL, processing_cost numeric(12,2) NOT NULL,
  support_cost numeric(12,2) NOT NULL, attributed_marketing_cost numeric(12,2) NOT NULL,
  contribution_margin numeric(14,2) NOT NULL
);
ALTER TABLE operational.website_sessions ADD CONSTRAINT fk_session_order FOREIGN KEY(matched_order_id) REFERENCES operational.orders(order_id) DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE operational.order_items (
  order_item_id bigint PRIMARY KEY, order_id bigint NOT NULL REFERENCES operational.orders,
  product_id integer NOT NULL REFERENCES operational.products, quantity smallint NOT NULL CHECK(quantity > 0),
  unit_price numeric(12,2) NOT NULL, unit_cost numeric(12,2) NOT NULL, discount_amount numeric(12,2) NOT NULL DEFAULT 0
);
CREATE TABLE operational.payments (
  payment_id bigint PRIMARY KEY, order_id bigint NOT NULL UNIQUE REFERENCES operational.orders,
  payment_method text NOT NULL, payment_status text NOT NULL, paid_amount numeric(14,2) NOT NULL, paid_at timestamp NOT NULL
);
CREATE TABLE operational.membership_plans (
  membership_plan_id smallint PRIMARY KEY, plan_name text NOT NULL UNIQUE, annual_price numeric(10,2) NOT NULL,
  support_level text NOT NULL, fulfillment_priority smallint NOT NULL
);
CREATE TABLE operational.consumer_memberships (
  membership_id integer PRIMARY KEY, customer_id integer NOT NULL REFERENCES operational.customers,
  membership_plan_id smallint NOT NULL REFERENCES operational.membership_plans, started_at date NOT NULL,
  ended_at date, status text NOT NULL CHECK(status IN ('active','churned','expired')), auto_renew boolean NOT NULL
);
CREATE TABLE operational.membership_billing_events (
  billing_event_id bigint PRIMARY KEY, membership_id integer NOT NULL REFERENCES operational.consumer_memberships,
  billing_date date NOT NULL, amount numeric(10,2) NOT NULL, event_type text NOT NULL CHECK(event_type IN ('new','renewal','failed','refund'))
);
CREATE TABLE operational.protection_plans (
  protection_plan_id bigint PRIMARY KEY, order_item_id bigint NOT NULL UNIQUE REFERENCES operational.order_items,
  coverage_months smallint NOT NULL, plan_revenue numeric(10,2) NOT NULL, expected_cost numeric(10,2) NOT NULL
);
CREATE TABLE operational.contract_tiers (
  contract_tier_id smallint PRIMARY KEY, tier_name text NOT NULL UNIQUE, annual_fee numeric(12,2) NOT NULL,
  response_hours integer NOT NULL, reserved_inventory boolean NOT NULL, payment_terms_days integer NOT NULL
);
CREATE TABLE operational.enterprise_contracts (
  contract_id integer PRIMARY KEY, enterprise_account_id integer NOT NULL REFERENCES operational.enterprise_accounts,
  contract_tier_id smallint NOT NULL REFERENCES operational.contract_tiers, start_date date NOT NULL, end_date date NOT NULL,
  status text NOT NULL CHECK(status IN ('active','expired','cancelled')), renewed_from_contract_id integer REFERENCES operational.enterprise_contracts,
  lifecycle_refresh boolean NOT NULL, CHECK(end_date > start_date)
);
CREATE TABLE operational.contract_entitlements (
  contract_id integer REFERENCES operational.enterprise_contracts, entitlement_name text NOT NULL, entitlement_value text NOT NULL,
  PRIMARY KEY(contract_id, entitlement_name)
);
CREATE TABLE operational.enterprise_opportunities (
  opportunity_id integer PRIMARY KEY, enterprise_account_id integer NOT NULL REFERENCES operational.enterprise_accounts,
  created_at date NOT NULL, qualified_at date, quoted_at date, negotiation_at date, won_at date, lost_at date,
  stage text NOT NULL, estimated_value numeric(14,2) NOT NULL, owner_team text NOT NULL
);
CREATE TABLE operational.quotes (
  quote_id integer PRIMARY KEY, opportunity_id integer NOT NULL REFERENCES operational.enterprise_opportunities,
  quote_date date NOT NULL, expiration_date date NOT NULL, quote_status text NOT NULL, quoted_amount numeric(14,2) NOT NULL,
  accepted_order_id bigint REFERENCES operational.orders
);
CREATE TABLE operational.quote_items (
  quote_item_id bigint PRIMARY KEY, quote_id integer NOT NULL REFERENCES operational.quotes,
  product_id integer NOT NULL REFERENCES operational.products, quantity integer NOT NULL CHECK(quantity > 0),
  unit_price numeric(12,2) NOT NULL, configuration_notes text
);
CREATE TABLE operational.inventory_reservations (
  reservation_id bigint PRIMARY KEY, enterprise_account_id integer NOT NULL REFERENCES operational.enterprise_accounts,
  product_id integer NOT NULL REFERENCES operational.products, warehouse_id smallint NOT NULL REFERENCES operational.warehouses,
  reserved_at date NOT NULL, expires_at date NOT NULL, quantity integer NOT NULL CHECK(quantity > 0), used_quantity integer NOT NULL CHECK(used_quantity >= 0),
  status text NOT NULL, CHECK(used_quantity <= quantity)
);
CREATE TABLE operational.inventory_movements (
  movement_id bigint PRIMARY KEY, product_id integer NOT NULL REFERENCES operational.products,
  warehouse_id smallint NOT NULL REFERENCES operational.warehouses, movement_at timestamp NOT NULL,
  pool text NOT NULL CHECK(pool IN ('consumer','enterprise')), movement_type text NOT NULL, quantity integer NOT NULL CHECK(quantity <> 0), reference_id bigint
);
CREATE TABLE operational.fulfillment_records (
  fulfillment_id bigint PRIMARY KEY, order_id bigint NOT NULL UNIQUE REFERENCES operational.orders,
  picked_at timestamp, packed_at timestamp, shipped_at timestamp, promised_at timestamp NOT NULL,
  delivered_at timestamp, assembly_required boolean NOT NULL, delay_reason text, fulfilled_on_time boolean NOT NULL
);
CREATE TABLE operational.shipments (
  shipment_id bigint PRIMARY KEY, fulfillment_id bigint NOT NULL UNIQUE REFERENCES operational.fulfillment_records,
  carrier text NOT NULL, service_level text NOT NULL, tracking_number text NOT NULL UNIQUE, shipping_cost numeric(10,2) NOT NULL
);
CREATE TABLE operational.support_events (
  support_event_id bigint PRIMARY KEY, customer_id integer NOT NULL REFERENCES operational.customers,
  order_id bigint REFERENCES operational.orders, opened_at timestamp NOT NULL, resolved_at timestamp,
  event_type text NOT NULL, estimated_cost numeric(10,2) NOT NULL, satisfaction_score smallint CHECK(satisfaction_score BETWEEN 1 AND 5)
);

CREATE INDEX idx_orders_date_segment ON operational.orders(order_date, segment);
CREATE INDEX idx_orders_customer_date ON operational.orders(customer_id, order_date);
CREATE INDEX idx_items_product_order ON operational.order_items(product_id, order_id);
CREATE INDEX idx_sessions_channel_date ON operational.website_sessions(channel_id, started_at);
CREATE INDEX idx_events_session_name ON operational.funnel_events(session_id, event_name);
CREATE INDEX idx_fulfillment_ontime ON operational.fulfillment_records(fulfilled_on_time, delivered_at);
CREATE INDEX idx_contract_account_dates ON operational.enterprise_contracts(enterprise_account_id, start_date, end_date);
CREATE INDEX idx_inventory_product ON operational.inventory(product_id, warehouse_id);
