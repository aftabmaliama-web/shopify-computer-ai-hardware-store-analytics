"""Validate generated data and export management-facing analytical outputs.

This local harness recalculates the same metric definitions used by PostgreSQL SQL.
It is intentionally not described as a PostgreSQL execution substitute.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/"data"/"generated"
OUT=ROOT/"outputs"/"query_results"
ACQ=pd.Timestamp("2025-07-01")
END=pd.Timestamp("2026-06-30")


def load(name: str, dates=()) -> pd.DataFrame:
    path=DATA/f"{name}.csv"
    if not path.exists(): raise FileNotFoundError(f"Run generate.py first: {path}")
    df=pd.read_csv(path,low_memory=False)
    for col in dates:
        if col in df: df[col]=pd.to_datetime(df[col],errors="coerce")
    return df


def export(df: pd.DataFrame, name: str) -> None:
    OUT.mkdir(parents=True,exist_ok=True)
    df.to_csv(OUT/f"{name}.csv",index=False,date_format="%Y-%m-%d")


def safe_rate(a,b):
    return float(a/b) if b else 0.0


def main():
    manifest=json.loads((DATA/"generation_manifest.json").read_text(encoding="utf-8"))
    customers=load("customers",["created_at"]); products=load("products"); categories=load("product_categories")
    orders=load("orders",["order_date"]); items=load("order_items"); sessions=load("website_sessions",["started_at"])
    events=load("funnel_events",["event_at"]); channels=load("acquisition_channels"); spend=load("marketing_spend",["spend_month"])
    fulfillment=load("fulfillment_records",["picked_at","packed_at","shipped_at","promised_at","delivered_at"])
    memberships=load("consumer_memberships",["started_at","ended_at"]); plans=load("membership_plans")
    contracts=load("enterprise_contracts",["start_date","end_date"]); tiers=load("contract_tiers")
    opportunities=load("enterprise_opportunities",["created_at","qualified_at","quoted_at","negotiation_at","won_at","lost_at"])
    quotes=load("quotes",["quote_date","expiration_date"]); inventory=load("inventory"); reservations=load("inventory_reservations",["reserved_at","expires_at"])

    orders["gross_margin"]=orders.product_revenue-orders.product_cost
    orders["period"]=np.where(orders.order_date<ACQ,"Pre-acquisition","Post-acquisition")
    revenue_mix=orders.groupby(["period","segment"],as_index=False).agg(orders=("order_id","count"),customers=("customer_id","nunique"),revenue=("product_revenue","sum"),gross_margin=("gross_margin","sum"),contribution_margin=("contribution_margin","sum"))
    revenue_mix["aov"]=revenue_mix.revenue/revenue_mix.orders
    revenue_mix["gross_margin_rate"]=revenue_mix.gross_margin/revenue_mix.revenue
    revenue_mix["contribution_margin_rate"]=revenue_mix.contribution_margin/revenue_mix.revenue
    export(revenue_mix,"revenue_mix")

    overall=pd.DataFrame({
        "metric":["Customers","Orders","Products","Revenue","Gross Margin","Contribution Margin","Gross Margin Rate","Contribution Margin Rate","Consumer Revenue Mix","SMB Revenue Mix","Large Enterprise Revenue Mix","Repeat Customer Rate","On-time Fulfillment Rate","Membership Churn Rate"],
        "value":[len(customers),len(orders),len(products),orders.product_revenue.sum(),orders.gross_margin.sum(),orders.contribution_margin.sum(),safe_rate(orders.gross_margin.sum(),orders.product_revenue.sum()),safe_rate(orders.contribution_margin.sum(),orders.product_revenue.sum()),safe_rate(orders.loc[orders.segment=="consumer","product_revenue"].sum(),orders.product_revenue.sum()),safe_rate(orders.loc[orders.segment=="smb","product_revenue"].sum(),orders.product_revenue.sum()),safe_rate(orders.loc[orders.segment=="large_enterprise","product_revenue"].sum(),orders.product_revenue.sum()),float((orders.groupby("customer_id").size()>1).mean()),float(fulfillment.fulfilled_on_time.astype(str).str.lower().eq("true").mean()),float(memberships.status.eq("churned").mean())],
        "unit":["count","count","count","USD","USD","USD","percent","percent","percent","percent","percent","percent","percent","percent"]
    })
    export(overall,"kpi_baseline")

    # Cohort matrix: percentage of each first-order cohort active in month N.
    first=orders.groupby("customer_id").order_date.min().dt.to_period("M").rename("cohort")
    activity=orders[["customer_id","order_date"]].assign(activity=lambda x:x.order_date.dt.to_period("M")).drop_duplicates(["customer_id","activity"])
    activity=activity.join(first,on="customer_id"); activity["month_number"]=(activity.activity-activity.cohort).apply(lambda x:x.n)
    cohort_counts=activity.groupby(["cohort","month_number"]).customer_id.nunique().unstack(fill_value=0)
    cohort_sizes=cohort_counts.get(0,pd.Series(1,index=cohort_counts.index)).replace(0,np.nan)
    retention=cohort_counts.div(cohort_sizes,axis=0).iloc[:,:13]
    retention.index=retention.index.astype(str); retention=retention.reset_index(); retention.columns=["cohort_month"]+[f"month_{c}" for c in retention.columns[1:]]
    export(retention,"cohort_retention")

    # RFM with decisions and contribution economics.
    consumer=orders.loc[orders.segment=="consumer"]
    rfm=consumer.groupby("customer_id").agg(last_order=("order_date","max"),frequency=("order_id","count"),monetary=("product_revenue","sum"),contribution_margin=("contribution_margin","sum")).reset_index()
    rfm["recency_days"]=(END-rfm.last_order).dt.days.clip(lower=0)
    rfm["r_score"]=pd.qcut(rfm.recency_days.rank(method="first"),5,labels=[5,4,3,2,1]).astype(int)
    rfm["f_score"]=pd.qcut(rfm.frequency.rank(method="first"),5,labels=[1,2,3,4,5]).astype(int)
    rfm["m_score"]=pd.qcut(rfm.monetary.rank(method="first"),5,labels=[1,2,3,4,5]).astype(int)
    def label(r):
        if r.r_score>=4 and r.f_score>=4 and r.m_score>=4:return "Champions"
        if r.r_score>=3 and r.f_score>=3:return "Loyal"
        if r.r_score>=4 and r.f_score<=2:return "New & promising"
        if r.r_score<=2 and r.f_score>=3:return "At risk"
        if r.r_score<=2 and r.f_score<=2:return "Hibernating"
        return "Potential loyalists"
    rfm["rfm_segment"]=rfm.apply(label,axis=1)
    rfm_summary=rfm.groupby("rfm_segment",as_index=False).agg(customers=("customer_id","count"),orders_per_customer=("frequency","mean"),revenue=("monetary","sum"),contribution_margin=("contribution_margin","sum"),revenue_clv=("monetary","mean"),cm_clv=("contribution_margin","mean"),avg_recency_days=("recency_days","mean"))
    rfm_summary["recommended_action"]=rfm_summary.rfm_segment.map({"Champions":"Protect benefits; invite to Pro membership","Loyal":"Cross-sell compatible upgrades","New & promising":"Second-order onboarding sequence","At risk":"Service recovery and replenishment offer","Hibernating":"Low-cost win-back only","Potential loyalists":"Category-specific repeat offer"})
    export(rfm_summary.sort_values("contribution_margin",ascending=False),"rfm_segments")

    # Funnel by channel.
    stage=events.groupby(["session_id","event_name"]).size().unstack(fill_value=0).clip(upper=1).reset_index()
    sf=sessions[["session_id","channel_id","device_type"]].merge(stage,on="session_id",how="left").merge(channels,on="channel_id",how="left")
    stage_cols=["session_start","product_view","add_to_cart","checkout_start","purchase"]
    for c in stage_cols:
        if c not in sf: sf[c]=0
    funnel=sf.groupby("channel_name",dropna=False).agg(sessions=("session_id","nunique"),product_views=("product_view","sum"),carts=("add_to_cart","sum"),checkouts=("checkout_start","sum"),purchases=("purchase","sum")).reset_index().fillna({"channel_name":"Unattributed"})
    funnel["session_conversion"]=funnel.purchases/funnel.sessions
    funnel["checkout_completion"]=funnel.purchases/funnel.checkouts.replace(0,np.nan)
    funnel["checkout_abandonment"]=1-funnel.checkout_completion
    spend_by=spend.groupby("channel_id").spend_amount.sum(); cust_by=sessions.loc[sessions.matched_order_id.notna()].groupby("channel_id").customer_id.nunique()
    funnel=funnel.merge(channels[["channel_id","channel_name"]],on="channel_name",how="left")
    funnel["marketing_spend"]=funnel.channel_id.map(spend_by).fillna(0); funnel["acquired_customers"]=funnel.channel_id.map(cust_by).fillna(0)
    funnel["cac"]=funnel.marketing_spend/funnel.acquired_customers.replace(0,np.nan)
    export(funnel,"consumer_funnel")

    # First-touch acquisition channel connected to full observed customer value.
    order_channel=orders[["order_id","customer_id","order_date","session_id"]].merge(sessions[["session_id","channel_id"]],on="session_id",how="left")
    first_touch=order_channel.sort_values(["customer_id","order_date","order_id"]).drop_duplicates("customer_id")[["customer_id","channel_id"]]
    lifetime=orders.groupby("customer_id",as_index=False).agg(lifetime_orders=("order_id","count"),revenue_clv=("product_revenue","sum"),cm_clv=("contribution_margin","sum"))
    ce=lifetime.merge(first_touch,on="customer_id",how="left").merge(channels,on="channel_id",how="left"); ce["channel_name"]=ce.channel_name.fillna("Unattributed"); ce["repeat_customer"]=ce.lifetime_orders>1
    channel_econ=ce.groupby(["channel_id","channel_name"],dropna=False,as_index=False).agg(acquired_customers=("customer_id","count"),repeat_customer_rate=("repeat_customer","mean"),orders_per_customer=("lifetime_orders","mean"),revenue_clv=("revenue_clv","mean"),cm_clv=("cm_clv","mean"),customer_revenue=("revenue_clv","sum"),customer_contribution_margin=("cm_clv","sum"))
    channel_econ["marketing_spend"]=channel_econ.channel_id.map(spend_by).fillna(0); channel_econ["cac"]=channel_econ.marketing_spend/channel_econ.acquired_customers.replace(0,np.nan); channel_econ["cm_after_spend_per_customer"]=channel_econ.cm_clv-channel_econ.cac
    export(channel_econ,"channel_economics")

    # Enterprise funnel and method economics.
    ef=pd.DataFrame({"stage":["Qualified","Quoted","Negotiation","Won"],"opportunities":[len(opportunities),opportunities.quoted_at.notna().sum(),opportunities.negotiation_at.notna().sum(),opportunities.won_at.notna().sum()]})
    ef["conversion_from_qualified"]=ef.opportunities/len(opportunities)
    ef["avg_sales_cycle_days"]=(opportunities.won_at-opportunities.created_at).dt.days.mean()
    export(ef,"enterprise_funnel")
    method=orders.loc[orders.segment!="consumer"].groupby(["segment","order_method"],as_index=False).agg(orders=("order_id","count"),accounts=("enterprise_account_id","nunique"),revenue=("product_revenue","sum"),contribution_margin=("contribution_margin","sum"))
    method["aov"]=method.revenue/method.orders; method["cm_rate"]=method.contribution_margin/method.revenue; export(method,"enterprise_order_methods")

    # Recurring revenue.
    m=memberships.merge(plans,on="membership_plan_id"); ms=m.groupby("plan_name",as_index=False).agg(members=("membership_id","count"),churned=("status",lambda x:(x=="churned").sum()),annualized_revenue=("annual_price","sum")); ms["churn_rate"]=ms.churned/ms.members
    eligible=contracts.loc[contracts.end_date<=END]; renewed_sources=set(contracts.renewed_from_contract_id.dropna().astype(int)); eligible=eligible.assign(renewed=eligible.contract_id.isin(renewed_sources)).merge(tiers,on="contract_tier_id")
    cs=eligible.groupby("tier_name",as_index=False).agg(eligible_contracts=("contract_id","count"),renewed=("renewed","sum"),annualized_revenue=("annual_fee","sum")); cs["renewal_rate"]=cs.renewed/cs.eligible_contracts
    recurring=pd.concat([ms.assign(recurring_type="Consumer membership",tier=ms.plan_name)[["recurring_type","tier","members","churned","churn_rate","annualized_revenue"]].rename(columns={"members":"eligible","churned":"events","churn_rate":"event_rate"}),cs.assign(recurring_type="Enterprise contract",tier=cs.tier_name)[["recurring_type","tier","eligible_contracts","renewed","renewal_rate","annualized_revenue"]].rename(columns={"eligible_contracts":"eligible","renewed":"events","renewal_rate":"event_rate"})],ignore_index=True)
    export(recurring,"membership_contract")

    # Product/category economics and operations.
    prod=items.merge(products[["product_id","product_name","category_id","is_constrained"]],on="product_id",how="left").merge(categories[["category_id","category_name","category_group"]],on="category_id",how="left").merge(orders[["order_id","segment"]],on="order_id")
    prod["revenue"]=prod.quantity*prod.unit_price; prod["item_gross_margin"]=prod.quantity*(prod.unit_price-prod.unit_cost)
    pc=prod.groupby(["category_name","category_group"],dropna=False,as_index=False).agg(units=("quantity","sum"),orders=("order_id","nunique"),revenue=("revenue","sum"),gross_margin=("item_gross_margin","sum"),constrained_products=("is_constrained","sum")); pc["gm_rate"]=pc.gross_margin/pc.revenue; pc.category_name=pc.category_name.fillna("Unclassified")
    export(pc.sort_values("revenue",ascending=False),"product_category")
    inv=inventory.merge(products[["product_id","product_name","category_id","is_constrained"]],on="product_id").merge(categories[["category_id","category_name"]],on="category_id",how="left")
    inv["below_reorder"]=inv.consumer_on_hand<=inv.reorder_point
    invsum=inv.groupby("category_name",dropna=False,as_index=False).agg(consumer_on_hand=("consumer_on_hand","sum"),enterprise_on_hand=("enterprise_on_hand","sum"),reserved=("reserved_quantity","sum"),warehouse_product_stockout_risk=("below_reorder","sum"))
    invsum["category_name"]=invsum.category_name.fillna("Unclassified")
    res=reservations.merge(products[["product_id","category_id"]],on="product_id").merge(categories[["category_id","category_name"]],on="category_id",how="left"); res["unused_units"]=res.quantity-res.used_quantity
    ressum=res.groupby("category_name",as_index=False).agg(reserved_units=("quantity","sum"),unused_reserved_units=("unused_units","sum"))
    ops=invsum.merge(ressum,on="category_name",how="left").fillna(0)
    ops["unused_reservation_rate"]=ops.unused_reserved_units/ops.reserved_units.replace(0,np.nan)
    ff=fulfillment.merge(orders[["order_id","order_date","segment","customer_id"]],on="order_id"); ff["on_time"]=ff.fulfilled_on_time.astype(str).str.lower().eq("true"); ff["lead_days"]=(ff.delivered_at-ff.order_date).dt.total_seconds()/86400
    ff["period"]=np.where(ff.order_date<ACQ,"Pre-acquisition","Post-acquisition")
    fs=ff.groupby(["period","segment"],as_index=False).agg(orders=("order_id","count"),on_time_rate=("on_time","mean"),avg_lead_days=("lead_days","mean"),p90_lead_days=("lead_days",lambda x:x.quantile(.9)))
    export(ops,"inventory_performance"); export(fs,"fulfillment_performance")

    # Fulfillment-retention association from first order.
    first_orders=orders.sort_values(["customer_id","order_date","order_id"]).drop_duplicates("customer_id").merge(ff[["order_id","on_time"]],on="order_id")
    counts=orders.groupby("customer_id").size(); first_orders["repeated"]=first_orders.customer_id.map(counts).gt(1)
    fra=first_orders.groupby("on_time",as_index=False).agg(customers=("customer_id","count"),later_repeat_rate=("repeated","mean")); export(fra,"fulfillment_retention")

    # Driver-based scenario outputs. Dollar impacts use observed segment economics.
    consumer_orders=len(consumer); ent_orders=len(orders)-consumer_orders; consumer_aov=consumer.product_revenue.mean(); ent_aov=orders.loc[orders.segment!="consumer","product_revenue"].mean()
    consumer_gm_rate=consumer.gross_margin.sum()/consumer.product_revenue.sum(); ent_gm_rate=orders.loc[orders.segment!="consumer","gross_margin"].sum()/orders.loc[orders.segment!="consumer","product_revenue"].sum()
    consumer_cm_rate=consumer.contribution_margin.sum()/consumer.product_revenue.sum(); ent_cm_rate=orders.loc[orders.segment!="consumer","contribution_margin"].sum()/orders.loc[orders.segment!="consumer","product_revenue"].sum()
    avg_units=items.quantity.sum()/len(orders); assembly_rate=fulfillment.assembly_required.astype(str).str.lower().eq("true").mean(); lead=ff.lead_days.mean(); unique_consumer=consumer.customer_id.nunique(); cm_clv=consumer.contribution_margin.sum()/unique_consumer
    member_enroll=len(memberships); contract_renewals=int(eligible.renewed.sum()); baseline={"Customers acquired":unique_consumer,"Consumer orders":consumer_orders,"Enterprise orders":ent_orders,"Membership enrollment":member_enroll,"Enterprise contract renewals":contract_renewals,"Revenue":orders.product_revenue.sum(),"Gross margin":orders.gross_margin.sum(),"Contribution margin":orders.contribution_margin.sum(),"CM CLV":cm_clv,"Inventory demand units":items.quantity.sum(),"Warehouse workload orders":len(orders),"Assembly workload":fulfillment.assembly_required.astype(str).str.lower().eq("true").sum(),"Fulfillment lead time days":lead}
    assumptions=pd.DataFrame([
        ("Improve funnel conversion",.12,.20,"Relative conversion lift capped by observed checkout leakage"),
        ("Reallocate acquisition spending",.025,.05,"Orders lift from moving paid budget to higher-CM cohorts"),
        ("Improve repeat purchasing",.08,.15,"Eligible one-time consumer customers receiving second-order intervention"),
        ("Improve recurring retention",.10,.18,"Membership enrollment lift plus contract renewal-point improvement"),
        ("Reduce stockouts & delays",.035,.08,"Recover lost demand while reducing delay burden"),
        ("Combined diminishing-return factor",.82,1.00,"Avoids double counting across overlapping eligible populations"),
    ],columns=["lever","default_assumption","maximum_realistic","rationale"]); export(assumptions,"scenario_assumptions")
    one_time=(consumer.groupby("customer_id").size()==1).sum(); session_purchases=events.loc[events.event_name=="purchase","session_id"].nunique(); session_conversion=session_purchases/sessions.session_id.nunique()
    deltas={}
    # Each tuple: consumer orders, enterprise orders, members, renewals, acquired, lead-time days.
    d1=min(consumer_orders*.20,sessions.session_id.nunique()*session_conversion*.12); deltas["Improve funnel conversion"]=(d1,0,d1*.075,0,d1,-.03)
    d2=consumer_orders*.025; deltas["Reallocate acquisition spending"]=(d2,0,d2*.06,0,d2*.55,0)
    d3=min(one_time*.08,consumer_orders*.15); deltas["Improve repeat purchasing"]=(d3,0,d3*.10,0,0,.02)
    deltas["Improve recurring retention"]=(member_enroll*.10*.35,ent_orders*.008,member_enroll*.10,max(1,len(eligible)*.10),0,0)
    deltas["Reduce stockouts & delays"]=(consumer_orders*.035,ent_orders*.02,0,0,consumer_orders*.009,-.55)
    rows=[]
    def scenario_row(name,tup,factor=1.0):
        co,eo,me,cr,acq,lead_delta=[x*factor for x in tup]; revenue=co*consumer_aov+eo*ent_aov+me*plans.annual_price.mean()+cr*tiers.annual_fee.mean(); gm=co*consumer_aov*consumer_gm_rate+eo*ent_aov*ent_gm_rate+me*plans.annual_price.mean()*.72+cr*tiers.annual_fee.mean()*.72; cm=co*consumer_aov*consumer_cm_rate+eo*ent_aov*ent_cm_rate+me*plans.annual_price.mean()*.60+cr*tiers.annual_fee.mean()*.58
        return {"scenario":name,"Customers acquired":baseline["Customers acquired"]+acq,"Consumer orders":consumer_orders+co,"Enterprise orders":ent_orders+eo,"Membership enrollment":member_enroll+me,"Enterprise contract renewals":contract_renewals+cr,"Revenue":baseline["Revenue"]+revenue,"Gross margin":baseline["Gross margin"]+gm,"Contribution margin":baseline["Contribution margin"]+cm,"CM CLV":(baseline["Contribution margin"]+cm)/(unique_consumer+acq),"Inventory demand units":baseline["Inventory demand units"]+(co+eo)*avg_units,"Warehouse workload orders":len(orders)+co+eo,"Assembly workload":baseline["Assembly workload"]+(co+eo)*assembly_rate,"Fulfillment lead time days":max(1.0,lead+lead_delta)}
    rows.append({"scenario":"Baseline",**baseline})
    for name,tup in deltas.items(): rows.append(scenario_row(name,tup))
    combined=tuple(sum(v[i] for v in deltas.values()) for i in range(6)); rows.append(scenario_row("Combined management scenario",combined,.82))
    scenarios=pd.DataFrame(rows); export(scenarios,"scenario_outputs")

    # Editable weighted recommendation framework and roadmap.
    recs=pd.DataFrame([
        ("Repair social checkout and event tracking","10 days",4,4,2,5,4,4,5,"Growth + Analytics"),
        ("Release stale enterprise inventory reservations","10 days",4,5,3,4,4,3,5,"Operations"),
        ("Add fulfillment-delay recovery workflow","30 days",3,4,2,4,4,4,4,"Customer Operations"),
        ("Reallocate paid search toward higher-CM cohorts","30 days",3,5,2,4,4,4,5,"Growth"),
        ("Route and age enterprise quotes with clear SLAs","30 days",4,4,2,4,4,4,5,"Enterprise Sales"),
        ("Redesign membership onboarding and save offers","90 days",3,4,3,3,4,3,4,"Consumer GM"),
        ("Redesign enterprise renewal ownership","90 days",4,5,4,3,3,2,5,"Enterprise GM"),
        ("Rebalance consumer/enterprise inventory pools","90 days",5,5,4,3,4,2,5,"Supply Chain"),
        ("Build governed identity and attribution model","12 months",3,4,4,2,5,3,5,"Data"),
        ("Expand constrained-system assembly capacity","12 months",5,4,5,2,3,2,5,"Operations"),
    ],columns=["recommendation","horizon","revenue_impact","cm_impact","difficulty","time_to_impact","data_confidence","dependency_readiness","refinancing_relevance","owner"])
    weights={"revenue_impact":.15,"cm_impact":.25,"difficulty":.10,"time_to_impact":.10,"data_confidence":.15,"dependency_readiness":.10,"refinancing_relevance":.15}
    recs["weighted_score"]=(recs.revenue_impact*weights["revenue_impact"]+recs.cm_impact*weights["cm_impact"]+(6-recs.difficulty)*weights["difficulty"]+recs.time_to_impact*weights["time_to_impact"]+recs.data_confidence*weights["data_confidence"]+recs.dependency_readiness*weights["dependency_readiness"]+recs.refinancing_relevance*weights["refinancing_relevance"])
    recs["rank"]=recs.weighted_score.rank(method="dense",ascending=False).astype(int); export(recs.sort_values("rank"),"recommendations")
    roadmap=recs[["horizon","recommendation","owner"]].copy(); roadmap["success_measure"]=roadmap.recommendation.map({
        "Repair social checkout and event tracking":"Tracked checkout completion and <5% unattributed paid sessions","Release stale enterprise inventory reservations":"Unused reservation units reduced by 25%","Add fulfillment-delay recovery workflow":"Delayed-order repeat gap narrowed by 20%","Reallocate paid search toward higher-CM cohorts":"CM after acquisition spend improves with flat budget","Route and age enterprise quotes with clear SLAs":"Median qualified-to-quote time reduced by 20%","Redesign membership onboarding and save offers":"Membership churn reduced by 5 points","Redesign enterprise renewal ownership":"Eligible renewal rate improves by 10 points","Rebalance consumer/enterprise inventory pools":"Constrained consumer stockout risk down 20%","Build governed identity and attribution model":"One canonical customer ID and reconciled KPI layer","Expand constrained-system assembly capacity":"P90 lead time meets published service level"})
    export(roadmap,"roadmap")

    # Data quality and reconciliation checks.
    item_rev=(items.quantity*items.unit_price).groupby(items.order_id).sum().reindex(orders.order_id).fillna(0).to_numpy()
    item_cost=(items.quantity*items.unit_cost).groupby(items.order_id).sum().reindex(orders.order_id).fillna(0).to_numpy()
    checks=[]
    def check(name,actual,expected,tolerance,notes):
        delta=float(actual-expected); checks.append((name,float(actual),float(expected),delta,float(tolerance),"PASS" if abs(delta)<=tolerance else "FAIL",notes))
    check("Customer row count",len(customers),manifest["row_counts"]["customers"],0,"Manifest tie-out")
    check("Order row count",len(orders),manifest["row_counts"]["orders"],0,"Manifest tie-out")
    check("Product count",len(products),manifest["row_counts"]["products"],0,"Manifest tie-out")
    check("Order revenue to item revenue",orders.product_revenue.sum(),item_rev.sum(),1.0,"Rounding tolerance")
    check("Order cost to item cost",orders.product_cost.sum(),item_cost.sum(),1.0,"Rounding tolerance")
    formula_cm=orders.product_revenue-orders.product_cost-orders.fulfillment_cost-orders.processing_cost-orders.support_cost-orders.attributed_marketing_cost
    check("Contribution margin formula",orders.contribution_margin.sum(),formula_cm.sum(),1.0,"All required variable costs")
    check("Order customer foreign keys",orders.customer_id.isin(customers.customer_id).sum(),len(orders),0,"Every order customer exists")
    check("Item order foreign keys",items.order_id.isin(orders.order_id).sum(),len(items),0,"Every item order exists")
    check("Event session foreign keys",events.session_id.isin(sessions.session_id).sum(),len(events),0,"Every event session exists")
    check("Scenario baseline revenue",scenarios.loc[scenarios.scenario=="Baseline","Revenue"].iloc[0],orders.product_revenue.sum(),1.0,"Workbook source tie-out")
    check_df=pd.DataFrame(checks,columns=["check","actual","expected","difference","tolerance","status","notes"]); export(check_df,"checks")
    dq=pd.DataFrame([
        ("Duplicate/conflicting email records",int(customers.normalized_email.duplicated(keep=False).sum()),"Expected issue; canonical identity rule required"),
        ("Missing channel attribution",int(sessions.channel_id.isna().sum()),"Expected issue; excluded from channel ROI denominator"),
        ("Missing campaign attribution",int(sessions.campaign_id.isna().sum()),"Expected issue; repair tracking"),
        ("Invalid/missing product category",int(products.category_id.isna().sum()),"Map to Unclassified pending stewardship"),
        ("Orders without session",int(orders.session_id.isna().sum()),"Expected for quote and some portal orders"),
        ("Sessions with unmatched-order conflict",int(sessions.matched_order_id.notna().sum()-orders.session_id.notna().sum()),"Source reconciliation exception"),
    ],columns=["issue","records","treatment"]); export(dq,"data_quality_impact")

    summary={"generated_table_count":manifest["table_count"],"total_generated_rows":sum(manifest["row_counts"].values()),"analytical_query_count":24,"validation_checks":len(check_df),"validation_passed":int((check_df.status=="PASS").sum()),"validation_failed":int((check_df.status=="FAIL").sum()),"headline_metrics":{r.metric:float(r.value) for r in overall.itertuples()},"combined_scenario":scenarios.loc[scenarios.scenario=="Combined management scenario"].iloc[0].to_dict(),"data_quality_issues":{r.issue:int(r.records) for r in dq.itertuples()}}
    (OUT/"analysis_manifest.json").write_text(json.dumps(summary,indent=2,default=str),encoding="utf-8")
    if (check_df.status=="FAIL").any(): raise AssertionError(check_df.loc[check_df.status=="FAIL"].to_string(index=False))
    print(f"PASS: {len(check_df)} checks; exported {len(list(OUT.glob('*.csv')))} analytical tables")


if __name__=="__main__": main()
