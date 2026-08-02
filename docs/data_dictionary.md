# Data dictionary

All operational tables live in `operational`; analytical tables and views live in `analytics`. Monetary amounts are USD. Timestamps are UTC-style synthetic timestamps without proprietary source-system meaning.

## Operational layer (34 tables)

| Table | Grain | Primary key | Purpose |
|---|---|---|---|
| acquisition_channels | one channel | channel_id | Paid, owned, earned, and direct acquisition taxonomy |
| product_categories | one category | category_id | Hardware category and margin band |
| products | one SKU | product_id | Catalog, price/cost, configuration, constraint, and compatibility attributes |
| product_compatibility | one product pair/rule | composite | Basic socket, memory, wattage, and form-factor relationships |
| system_configurations | one predefined build | configuration_id | Consumer and enterprise system templates |
| system_configuration_components | one component role per build | composite | CPU, motherboard, RAM, GPU, PSU, cooling, and chassis assignments |
| enterprise_accounts | one business account | enterprise_account_id | SMB and large-enterprise commercial accounts |
| customers | one source customer record | customer_id | Consumer or account-linked customer identity |
| consumer_profiles | one consumer | customer_id | Platform and use-case flags |
| enterprise_contacts | one account contact | contact_id | Authorized purchasing contacts and roles |
| customer_addresses | one customer address | address_id | Shipping/billing geography |
| warehouses | one physical warehouse | warehouse_id | Region and daily order/assembly capacity |
| inventory | one warehouse/product position | composite | Consumer and enterprise pools, reservations, reorder point |
| marketing_spend | one month/channel | composite | Spend, impressions, and clicks |
| website_sessions | one session | session_id | Channel, campaign, device, customer, and order linkage |
| funnel_events | one session event | event_id | Exposure through membership enrollment |
| orders | one completed order | order_id | Segment, method, revenue, cost, and contribution economics |
| order_items | one order line | order_item_id | Product, quantity, price, cost, and discount |
| payments | one payment per order | payment_id | Method, status, amount, and time |
| membership_plans | one consumer plan | membership_plan_id | Plus and Pro pricing/service levels |
| consumer_memberships | one membership episode | membership_id | Enrollment, status, churn, and auto-renewal |
| membership_billing_events | one membership billing event | billing_event_id | New, renewal, failed, or refund billing event |
| protection_plans | one protected order item | protection_plan_id | Separate product protection attachment |
| contract_tiers | one enterprise tier | contract_tier_id | Standard/Premier service and entitlement policy |
| enterprise_contracts | one contract term | contract_id | Account, tier, dates, status, renewal lineage |
| contract_entitlements | one contract entitlement | composite | Support response and inventory reservation rights |
| enterprise_opportunities | one opportunity | opportunity_id | Qualified-to-quote-to-negotiation-to-win dates |
| quotes | one quote | quote_id | Status, amount, expiry, and accepted order |
| quote_items | one quote line | quote_item_id | Enterprise product/configuration request |
| inventory_reservations | one account/product reservation | reservation_id | Quantity, usage, expiry, and status |
| inventory_movements | one stock movement | movement_id | Receipt, sale, reservation, release, or adjustment |
| fulfillment_records | one fulfillment per order | fulfillment_id | Pick/pack/ship/deliver timestamps and delay reason |
| shipments | one shipment per fulfillment | shipment_id | Carrier, service level, tracking, and cost |
| support_events | one service event | support_event_id | Type, resolution, cost, and satisfaction |

## Analytical layer

| Object | Grain / definition |
|---|---|
| dim_date | one calendar day with acquisition-period flag |
| dim_customer | one source customer with canonicalized email |
| dim_enterprise_account | one enterprise account |
| dim_product | one product enriched with category attributes |
| dim_channel | one acquisition channel |
| dim_warehouse | one warehouse and capacity profile |
| dim_membership_plan | one consumer membership tier |
| dim_contract_tier | one enterprise support tier |
| fact_orders | one completed order with gross and contribution margin |
| fact_order_items | one order line |
| fact_sessions | one website session |
| fact_funnel_events | one funnel event |
| fact_fulfillment | one order fulfillment enriched with customer/segment |
| fact_marketing_spend | one month/channel spend record |
| fact_membership_activity | one membership episode enriched with plan |
| fact_contract_activity | one contract term enriched with tier |
| fact_enterprise_opportunities | one enterprise opportunity |
| v_order_economics | completed orders plus gross- and contribution-margin rates |
| v_customer_order_sequence | customer order sequence, lag, and order number |

## Core metric definitions

- **Gross margin:** product revenue minus product cost.
- **Contribution margin:** product revenue minus product cost, fulfillment, processing, estimated support, and attributed acquisition/affiliate costs.
- **Repeat customer rate:** share of observed purchasing customers with more than one completed order.
- **Observed CLV:** cumulative customer revenue over the 24-month window; it is historical, not a forward discounted estimate.
- **CM CLV:** cumulative contribution margin per observed customer.
- **Session conversion:** sessions with a purchase event divided by sessions.
- **Checkout completion:** purchase sessions divided by checkout-start sessions.
- **On-time rate:** fulfillments flagged on time divided by completed fulfillments.
- **Contract renewal rate:** eligible expired contract terms with a successor renewal record divided by eligible terms.
