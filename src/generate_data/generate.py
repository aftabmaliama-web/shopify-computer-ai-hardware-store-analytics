"""Generate a deterministic synthetic Shopify-style merchant dataset.

The generator intentionally creates several operating and data-quality weaknesses.
No record is sourced from Shopify or any real merchant.
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "generated"
SAMPLE = ROOT / "data" / "samples"
START = pd.Timestamp("2024-07-01")
END = pd.Timestamp("2026-06-30 23:59:59")
ACQUISITION = pd.Timestamp("2025-07-01")
LOG = logging.getLogger("merchant_generator")


def write(df: pd.DataFrame, name: str, sample_rows: int = 250) -> None:
    df=df.copy()
    for column in df.columns:
        if pd.api.types.is_numeric_dtype(df[column]) and (column.endswith("_id") or df[column].isna().any()):
            values=pd.to_numeric(df[column],errors="coerce")
            if values.dropna().mod(1).eq(0).all(): df[column]=values.astype("Int64")
    OUT.mkdir(parents=True, exist_ok=True)
    SAMPLE.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    df.head(sample_rows).to_csv(SAMPLE / f"{name}_sample.csv", index=False, date_format="%Y-%m-%d %H:%M:%S")
    LOG.info("%-36s %10s rows", name, f"{len(df):,}")


def random_dates(rng: np.random.Generator, n: int, start=START, end=END) -> pd.DatetimeIndex:
    seconds = int((end - start).total_seconds())
    return start + pd.to_timedelta(rng.integers(0, seconds + 1, n), unit="s")


def build_reference(rng: np.random.Generator, product_count: int = 180) -> tuple[pd.DataFrame, pd.DataFrame]:
    category_specs = [
        (1, "CPUs", "components", "medium", 220, 750, .70),
        (2, "GPUs", "components", "low", 300, 2200, .83),
        (3, "Motherboards", "components", "medium", 130, 650, .68),
        (4, "RAM", "components", "medium", 55, 620, .60),
        (5, "SSDs & Storage", "components", "medium", 60, 850, .62),
        (6, "Power Supplies", "components", "high", 70, 330, .58),
        (7, "Cooling", "components", "high", 35, 280, .55),
        (8, "Cases", "components", "high", 60, 350, .57),
        (9, "Laptops", "systems", "medium", 650, 3200, .74),
        (10, "Prebuilt Desktops", "systems", "medium", 750, 3500, .72),
        (11, "Gaming Systems", "systems", "medium", 1200, 4800, .74),
        (12, "Advanced Workstations", "systems", "low", 3200, 15000, .79),
        (13, "Servers", "systems", "medium", 2500, 18000, .76),
        (14, "Networking", "infrastructure", "high", 90, 1800, .60),
        (15, "Monitors", "peripherals", "medium", 130, 1500, .66),
        (16, "Keyboards & Mice", "accessories", "high", 20, 250, .48),
        (17, "Cables & Adapters", "accessories", "high", 8, 120, .40),
        (18, "Services & Support", "services", "high", 99, 2500, .28),
    ]
    calibration_path = ROOT / "data" / "processed" / "reference_calibration.json"
    if calibration_path.exists():
        calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
        source_categories = calibration.get("pc_parts", {}).get("categories", {})
        mapping = {
            1:["cpu"], 2:["video-card"], 3:["motherboard"], 4:["memory"],
            5:["internal-hard-drive","external-hard-drive"], 6:["power-supply"],
            7:["cpu-cooler","case-fan"], 8:["case"], 15:["monitor"],
            16:["keyboard","mouse","headphones"], 17:["case-accessory","thermal-paste"],
        }
        adjusted=[]
        for spec in category_specs:
            values=[source_categories.get(x,{}) for x in mapping.get(spec[0],[])]
            lows=[x.get("price_p10") for x in values if x.get("price_p10",0)>0]
            highs=[x.get("price_p90") for x in values if x.get("price_p90",0)>0]
            if lows and highs:
                low=max(5.0,float(np.median(lows))); high=max(low*1.5,float(np.median(highs)))
                spec=(*spec[:4],low,high,spec[6])
            adjusted.append(spec)
        category_specs=adjusted
    categories = pd.DataFrame(category_specs, columns=["category_id", "category_name", "category_group", "margin_band", "low", "high", "cost_ratio"])
    clean_categories = categories[["category_id", "category_name", "category_group", "margin_band"]].copy()
    weights = np.array([10, 14, 10, 12, 13, 8, 8, 7, 12, 10, 10, 12, 10, 7, 7, 5, 3, 2], dtype=float)
    weights /= weights.sum()
    category_ids = rng.choice(categories.category_id, product_count, p=weights)
    rows = []
    for pid, cid in enumerate(category_ids, 1):
        spec = categories.loc[categories.category_id == cid].iloc[0]
        price = round(float(np.exp(rng.uniform(np.log(spec.low), np.log(spec.high)))), 2)
        category_name = spec.category_name
        dirty_cid = np.nan if rng.random() < .012 else int(cid)
        if rng.random() < .018:
            dirty_cid = 17 if cid not in (16, 17) else 4
        rows.append({
            "product_id": pid, "sku": f"HW-{cid:02d}-{pid:04d}",
            "product_name": f"{category_name.rstrip('s')} Series {pid:03d}", "category_id": dirty_cid,
            "list_price": price, "unit_cost": round(price * float(np.clip(rng.normal(spec.cost_ratio, .025), .25, .90)), 2),
            "is_configurable": cid in (10, 11, 12, 13), "is_constrained": cid in (2, 4, 12, 13) and rng.random() < .58,
            "active": rng.random() > .025,
            "socket_type": rng.choice(["AM5", "LGA1700", "sTR5", None]) if cid in (1, 3, 7) else None,
            "memory_type": rng.choice(["DDR4", "DDR5", "ECC DDR5"]) if cid in (3, 4, 12, 13) else None,
            "wattage": int(rng.choice([550, 650, 750, 850, 1000, 1200])) if cid in (2, 6, 10, 11, 12) else None,
            "form_factor": rng.choice(["ATX", "mATX", "E-ATX"]) if cid in (3, 8, 10, 11, 12) else None,
        })
    products = pd.DataFrame(rows)
    return clean_categories, products


def build_customers(rng: np.random.Generator, customer_count: int) -> tuple[pd.DataFrame, ...]:
    n_consumer = int(customer_count * .8667)
    n_smb = int(customer_count * .0933)
    n_large = customer_count - n_consumer - n_smb
    account_count = max(1, int((n_smb + n_large) * .72))
    account_segments = np.where(np.arange(account_count) < int(account_count * .72), "smb", "large_enterprise")
    rng.shuffle(account_segments)
    accounts = pd.DataFrame({
        "enterprise_account_id": np.arange(1, account_count + 1),
        "account_name": [f"Anonymous Business {i:04d}" for i in range(1, account_count + 1)],
        "segment": account_segments,
        "industry": rng.choice(["technology", "healthcare", "education", "professional_services", "manufacturing", "media"], account_count),
        "approved_credit_limit": np.where(account_segments == "smb", rng.integers(15000, 120001, account_count), rng.integers(125000, 1500001, account_count)),
        "portal_enabled": rng.random(account_count) < np.where(account_segments == "smb", .78, .61),
    })
    segments = np.array(["consumer"] * n_consumer + ["smb"] * n_smb + ["large_enterprise"] * n_large)
    customer_ids = np.arange(1, customer_count + 1)
    enterprise_account_id = np.full(customer_count, np.nan)
    for seg in ("smb", "large_enterprise"):
        customer_idx = np.where(segments == seg)[0]
        account_ids = accounts.loc[accounts.segment == seg, "enterprise_account_id"].to_numpy()
        enterprise_account_id[customer_idx] = rng.choice(account_ids, len(customer_idx))
    first = rng.choice(["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Avery", "Cameron", "Drew", "Sam"], customer_count)
    last = rng.choice(["Lee", "Patel", "Smith", "Garcia", "Kim", "Nguyen", "Brown", "Wilson", "Davis", "Clark"], customer_count)
    emails = np.array([f"{first[i].lower()}.{last[i].lower()}.{i+1}@example.test" for i in range(customer_count)], dtype=object)
    dirty_idx = rng.choice(customer_count, max(1, int(customer_count * .022)), replace=False)
    source_idx = rng.integers(0, max(1, n_consumer), len(dirty_idx))
    emails[dirty_idx] = emails[source_idx]
    case_idx = rng.choice(customer_count, max(1, int(customer_count * .018)), replace=False)
    emails[case_idx] = np.char.upper(emails[case_idx].astype(str))
    missing_idx = rng.choice(customer_count, max(1, int(customer_count * .006)), replace=False)
    emails[missing_idx] = None
    normalized = np.array([str(x).strip().lower() if x is not None else None for x in emails], dtype=object)
    quality = np.where(pd.isna(emails), "missing_email", "clean")
    quality[dirty_idx] = "possible_duplicate"
    quality[case_idx] = "case_conflict"
    customers = pd.DataFrame({
        "customer_id": customer_ids, "enterprise_account_id": enterprise_account_id,
        "segment": segments, "email": emails, "normalized_email": normalized,
        "first_name": first, "last_name": last,
        "created_at": random_dates(rng, customer_count, pd.Timestamp("2022-01-01"), END), "identity_quality": quality,
    })
    profiles = customers.loc[customers.segment == "consumer", ["customer_id"]].copy()
    profiles["preferred_platform"] = rng.choice(["windows", "linux", "mixed", "console_adjacent"], len(profiles), p=[.66, .12, .17, .05])
    profiles["gamer_flag"] = rng.random(len(profiles)) < .48
    profiles["creator_flag"] = rng.random(len(profiles)) < .26
    profiles["diy_builder_flag"] = rng.random(len(profiles)) < .43
    enterprise_customers = customers.loc[customers.segment != "consumer", ["customer_id", "enterprise_account_id"]].copy()
    contacts = enterprise_customers.reset_index(drop=True)
    contacts.insert(0, "contact_id", np.arange(1, len(contacts) + 1))
    contacts["role_title"] = rng.choice(["IT Manager", "Procurement Manager", "CTO", "Systems Engineer", "Operations Director"], len(contacts))
    contacts["authorized_buyer"] = rng.random(len(contacts)) < .72
    contacts=contacts[["contact_id","enterprise_account_id","customer_id","role_title","authorized_buyer"]]
    addresses = customers[["customer_id"]].copy()
    addresses.insert(0, "address_id", np.arange(1, len(addresses) + 1))
    addresses["address_type"] = "shipping"
    addresses["city"] = rng.choice(["Atlanta", "Austin", "Boston", "Chicago", "Denver", "New York", "Phoenix", "Seattle"], len(addresses))
    addresses["state_code"] = addresses.city.map({"Atlanta":"GA","Austin":"TX","Boston":"MA","Chicago":"IL","Denver":"CO","New York":"NY","Phoenix":"AZ","Seattle":"WA"})
    addresses["postal_code"] = [f"{x:05d}" for x in rng.integers(10000, 99999, len(addresses))]
    addresses["country_code"] = "US"
    return customers, profiles, accounts, contacts, addresses


def build_sessions_and_orders(rng: np.random.Generator, customers: pd.DataFrame, products: pd.DataFrame, order_count: int):
    channels = pd.DataFrame([
        (1, "Direct", "direct"), (2, "Organic Search", "earned"), (3, "Paid Search", "paid"),
        (4, "Affiliate", "paid"), (5, "Paid Social", "paid"), (6, "Email", "owned"), (7, "Referral", "earned")
    ], columns=["channel_id", "channel_name", "channel_group"])
    n_consumer = int(order_count * .90)
    n_smb = int(order_count * .08)
    n_large = order_count - n_consumer - n_smb
    order_segments = np.array(["consumer"] * n_consumer + ["smb"] * n_smb + ["large_enterprise"] * n_large)
    order_dates = random_dates(rng, order_count)
    order_customer = np.zeros(order_count, dtype=int)
    for seg, n in [("consumer", n_consumer), ("smb", n_smb), ("large_enterprise", n_large)]:
        idx = np.where(order_segments == seg)[0]
        ids = customers.loc[customers.segment == seg, "customer_id"].to_numpy()
        active = rng.choice(ids, min(len(ids), max(1, int(len(ids) * .88))), replace=False)
        one_time_n = int(len(active) * (.70 if seg == "consumer" else .35))
        repeats = active[one_time_n:]
        selected = np.concatenate([active[:one_time_n], rng.choice(repeats, len(idx) - one_time_n, replace=True)])
        rng.shuffle(selected)
        order_customer[idx] = selected
    order_ids = np.arange(1, order_count + 1, dtype=np.int64)
    warehouse_ids = rng.choice([1,2,3], order_count, p=[.40,.34,.26])
    order_method = np.where(order_segments == "consumer", "checkout", np.where(order_segments == "smb", rng.choice(["portal","quote"], order_count, p=[.68,.32]), "quote"))
    account_map = customers.set_index("customer_id").enterprise_account_id
    order_accounts = pd.Series(order_customer).map(account_map).to_numpy()

    product_categories = products.category_id.fillna(17).astype(int).to_numpy()
    pools = {
        "consumer": np.where(np.isin(product_categories, np.arange(1,18)))[0],
        "smb": np.where(np.isin(product_categories, [4,5,9,10,12,13,14,15]))[0],
        "large_enterprise": np.where(np.isin(product_categories, [2,4,9,12,13,14]))[0],
    }
    item_rows, order_totals, order_costs = [], np.zeros(order_count), np.zeros(order_count)
    item_id = 1
    for i in range(order_count):
        seg = order_segments[i]
        line_count = int(rng.choice([1,2,3] if seg == "consumer" else [1,2,3,4], p=[.72,.22,.06] if seg == "consumer" else [.40,.34,.18,.08]))
        choices = rng.choice(pools[seg], line_count, replace=False)
        for pidx in choices:
            p = products.iloc[pidx]
            qty = 1 if seg == "consumer" else int(rng.integers(1, 4 if seg == "smb" else 7))
            discount = float(rng.uniform(.00, .08 if seg == "consumer" else .18))
            price = float(p.list_price) * (1 - discount)
            cost = float(p.unit_cost)
            item_rows.append((item_id, order_ids[i], int(p.product_id), qty, price, cost, price * qty * discount))
            order_totals[i] += price * qty
            order_costs[i] += cost * qty
            item_id += 1
    items = pd.DataFrame(item_rows, columns=["order_item_id","order_id","product_id","quantity","unit_price","unit_cost","discount_amount"])
    target_total = 150_000_000.0
    target_share = {"consumer":.55, "smb":.25, "large_enterprise":.20}
    scale = {}
    for seg in target_share:
        mask = order_segments == seg
        scale[seg] = target_total * target_share[seg] / order_totals[mask].sum()
    scale_arr = np.array([scale[x] for x in order_segments])
    order_totals *= scale_arr
    items["unit_price"] *= items.order_id.map(pd.Series(scale_arr, index=order_ids)).to_numpy()
    items["discount_amount"] *= items.order_id.map(pd.Series(scale_arr, index=order_ids)).to_numpy()
    # Scale price and cost together so category margin structure survives revenue calibration.
    order_costs *= scale_arr
    items["unit_cost"] *= items.order_id.map(pd.Series(scale_arr, index=order_ids)).to_numpy()
    items[["unit_price","unit_cost","discount_amount"]]=items[["unit_price","unit_cost","discount_amount"]].round(2)
    order_totals=(items.quantity*items.unit_price).groupby(items.order_id).sum().reindex(order_ids).to_numpy()
    order_costs=(items.quantity*items.unit_cost).groupby(items.order_id).sum().reindex(order_ids).to_numpy()

    session_count = max(5_000, int(order_count * 2.2))
    session_ids = np.arange(1, session_count + 1, dtype=np.int64)
    session_dates = random_dates(rng, session_count)
    channel_probs = np.array([.19,.23,.22,.09,.14,.08,.05])
    session_channels = rng.choice(np.arange(1,8), session_count, p=channel_probs).astype(float)
    missing_channel = rng.random(session_count) < .035
    session_channels[missing_channel] = np.nan
    session_customers = np.where(rng.random(session_count) < .58, rng.choice(customers.customer_id, session_count), np.nan)
    matched_order = np.full(session_count, np.nan)
    eligible_order_idx = np.where((order_segments == "consumer") | ((order_segments == "smb") & (order_method == "portal")))[0]
    match_n = min(len(eligible_order_idx), int(session_count * .42))
    selected_orders = rng.choice(eligible_order_idx, match_n, replace=False)
    # Channel-sensitive matching embeds observable conversion gaps. Paid Social is
    # Paid Social has the lowest modeled conversion rate; Direct and Email convert best.
    match_factor={1:1.55,2:1.15,3:.78,4:.88,5:.28,6:1.65,7:1.20}
    match_weights=np.array([match_factor.get(int(c),.45) if pd.notna(c) else .45 for c in session_channels],dtype=float)
    matched_sessions = rng.choice(session_count, match_n, replace=False,p=match_weights/match_weights.sum())
    # Pair lower-quality acquisition channels with lower-frequency customers so
    # channel CLV analysis can reveal the intended paid-search/social weakness.
    customer_order_counts=pd.Series(order_customer).value_counts()
    selected_frequency=pd.Series(order_customer[selected_orders]).map(customer_order_counts).to_numpy()
    selected_orders=selected_orders[np.argsort(selected_frequency+rng.random(match_n)*.75)]
    channel_quality={5:0.0,3:1.0,4:1.5,2:2.5,7:3.0,1:4.0,6:4.5}
    session_quality=np.array([channel_quality.get(int(session_channels[x]),.5) if pd.notna(session_channels[x]) else .5 for x in matched_sessions])
    matched_sessions=matched_sessions[np.argsort(session_quality+rng.random(match_n)*.45)]
    blend_positions=rng.choice(match_n,int(match_n*.60),replace=False)
    blended=matched_sessions[blend_positions].copy(); rng.shuffle(blended); matched_sessions[blend_positions]=blended
    session_dates=session_dates.to_numpy(copy=True)
    session_dates[matched_sessions]=(
        order_dates[selected_orders]-pd.to_timedelta(rng.integers(5,91,match_n),unit="m")
    ).to_numpy()
    matched_order[matched_sessions] = order_ids[selected_orders]
    session_customers[matched_sessions] = order_customer[selected_orders]
    order_session = np.full(order_count, np.nan)
    order_session[selected_orders] = session_ids[matched_sessions]
    # Inject a small reconciliation issue by dropping the session link on some orders.
    drop_link = rng.choice(selected_orders, max(1, int(match_n * .018)), replace=False)
    order_session[drop_link] = np.nan
    campaigns = np.array([f"CMP-{x:03d}" for x in rng.integers(1, 91, session_count)], dtype=object)
    campaigns[rng.random(session_count) < .14] = None
    sessions = pd.DataFrame({
        "session_id":session_ids, "customer_id":session_customers, "channel_id":session_channels,
        "campaign_id":campaigns, "started_at":session_dates,
        "device_type":rng.choice(["desktop","mobile","tablet"], session_count, p=[.49,.46,.05]),
        "segment":rng.choice(["consumer","smb"], session_count, p=[.94,.06]),
        "matched_order_id":matched_order,
        "attribution_quality":np.where(pd.isna(session_channels),"missing_channel",np.where(pd.isna(campaigns),"missing_campaign","complete")),
    })
    channel_for_order = pd.Series(session_channels, index=session_ids).reindex(order_session).to_numpy()
    first_order_flag = pd.Series(order_dates).groupby(order_customer).rank(method="first").to_numpy() == 1
    monthly_spend_map = {3:94.0,4:48.0,5:82.0}
    marketing_cost = np.array([monthly_spend_map.get(int(c), 0.0) if pd.notna(c) and first_order_flag[i] else 0.0 for i,c in enumerate(channel_for_order)])
    # Affiliate revenue carries an order-level commission, producing high revenue
    # but weaker contribution economics despite apparently attractive volume.
    marketing_cost += np.where(channel_for_order==4,order_totals*.055,0.0)
    fulfillment_cost = np.round(np.where(order_segments=="consumer", rng.uniform(12,35,order_count), np.where(order_segments=="smb",rng.uniform(35,95,order_count),rng.uniform(90,260,order_count))),2)
    processing = np.round(order_totals * np.where(order_method=="quote", .009, .024),2)
    support_cost = np.round(np.where(order_segments=="consumer", rng.uniform(3,16,order_count), np.where(order_segments=="smb",rng.uniform(25,90,order_count),rng.uniform(80,300,order_count))),2)
    marketing_cost=np.round(marketing_cost,2)
    contribution = np.round(order_totals-order_costs-fulfillment_cost-processing-support_cost-marketing_cost,2)
    orders = pd.DataFrame({
        "order_id":order_ids,"customer_id":order_customer,"enterprise_account_id":order_accounts,
        "session_id":order_session,"order_date":order_dates,"segment":order_segments,"order_method":order_method,
        "warehouse_id":warehouse_ids,"status":"completed","product_revenue":order_totals,"product_cost":order_costs,
        "fulfillment_cost":fulfillment_cost,"processing_cost":processing,"support_cost":support_cost,
        "attributed_marketing_cost":marketing_cost,"contribution_margin":contribution,
    })
    payments = pd.DataFrame({
        "payment_id":order_ids,"order_id":order_ids,
        "payment_method":np.where(order_method=="quote","invoice",rng.choice(["card","paypal","shop_pay"], order_count)),
        "payment_status":"paid","paid_amount":order_totals,"paid_at":order_dates + pd.to_timedelta(rng.integers(0,48,order_count),unit="h")
    })
    return channels, sessions, orders, items, payments


def build_funnel(rng: np.random.Generator, sessions: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    rates = {1:(.83,.46,.25),2:(.80,.41,.21),3:(.76,.35,.15),4:(.78,.39,.18),5:(.71,.30,.075),6:(.86,.48,.27),7:(.82,.44,.23)}
    constrained = products.loc[products.is_constrained, "product_id"].to_numpy()
    any_products = products.product_id.to_numpy()
    rows=[]; event_id=1
    for s in sessions.itertuples(index=False):
        channel = int(s.channel_id) if pd.notna(s.channel_id) else 3
        view_rate, cart_rate, checkout_rate = rates[channel]
        purchased = pd.notna(s.matched_order_id)
        stage = ["exposure","click","session_start"]
        if purchased or rng.random() < view_rate: stage.append("product_view")
        if purchased or ("product_view" in stage and rng.random() < cart_rate/view_rate): stage.append("add_to_cart")
        if purchased or ("add_to_cart" in stage and rng.random() < checkout_rate/cart_rate): stage.append("checkout_start")
        if purchased: stage.append("purchase")
        product_id = int(rng.choice(constrained if rng.random()<.16 else any_products))
        inventory_block = (product_id in constrained) and (not purchased) and ("checkout_start" in stage) and rng.random()<.34
        for offset, name in enumerate(stage):
            metadata = json.dumps({"inventory_blocked": bool(inventory_block and name=="checkout_start")})
            rows.append((event_id,int(s.session_id),s.started_at+pd.Timedelta(minutes=offset*3),name,product_id if name in ("product_view","add_to_cart","checkout_start") else None,metadata))
            event_id+=1
    return pd.DataFrame(rows,columns=["event_id","session_id","event_at","event_name","product_id","event_metadata"])


def build_recurring(rng: np.random.Generator, customers: pd.DataFrame, accounts: pd.DataFrame):
    plans = pd.DataFrame([(1,"Plus",99.0,"priority",2),(2,"Pro",199.0,"premium",1)], columns=["membership_plan_id","plan_name","annual_price","support_level","fulfillment_priority"])
    consumer_ids=customers.loc[customers.segment=="consumer","customer_id"].to_numpy()
    member_count=min(len(consumer_ids),7000)
    member_ids=rng.choice(consumer_ids,member_count,replace=False)
    starts=random_dates(rng,member_count,START,END-pd.Timedelta(days=30)).normalize()
    post=starts>=ACQUISITION
    churn_prob=np.where(post,.48,.24)
    churned=rng.random(member_count)<churn_prob
    ends=pd.Series(pd.NaT,index=np.arange(member_count),dtype="datetime64[ns]")
    churn_days=np.where(post,rng.integers(30,181,member_count),rng.integers(60,331,member_count))
    ends.loc[churned]=starts[churned]+pd.to_timedelta(churn_days[churned],unit="D")
    ends=ends.where(ends<=END.normalize(),pd.NaT)
    status=np.where(ends.notna(),"churned","active")
    memberships=pd.DataFrame({"membership_id":np.arange(1,member_count+1),"customer_id":member_ids,"membership_plan_id":rng.choice([1,2],member_count,p=[.71,.29]),"started_at":starts,"ended_at":ends,"status":status,"auto_renew":rng.random(member_count)<.72})
    bill_rows=[]; bid=1
    price_map={1:99.,2:199.}
    for m in memberships.itertuples(index=False):
        bill_rows.append((bid,m.membership_id,m.started_at,price_map[m.membership_plan_id],"new")); bid+=1
        renewal=m.started_at+pd.Timedelta(days=365)
        if renewal<=END.normalize() and (pd.isna(m.ended_at) or renewal<m.ended_at):
            bill_rows.append((bid,m.membership_id,renewal,price_map[m.membership_plan_id],"renewal")); bid+=1
        if m.status=="churned" and rng.random()<.16:
            bill_rows.append((bid,m.membership_id,m.ended_at,0.,"failed")); bid+=1
    billing=pd.DataFrame(bill_rows,columns=["billing_event_id","membership_id","billing_date","amount","event_type"])
    tiers=pd.DataFrame([(1,"Standard",2400.,8,False,30),(2,"Premier",7200.,2,True,45)],columns=["contract_tier_id","tier_name","annual_fee","response_hours","reserved_inventory","payment_terms_days"])
    account_ids=accounts.enterprise_account_id.to_numpy(); contract_count=min(2500,len(account_ids)*2)
    contract_accounts=rng.choice(account_ids,contract_count,replace=True)
    cstarts=random_dates(rng,contract_count,pd.Timestamp("2023-07-01"),pd.Timestamp("2025-12-31")).normalize()
    cends=cstarts+pd.to_timedelta(365,unit="D")
    eligible=cends<=END.normalize()
    renewal_prob=np.where(cstarts<ACQUISITION,.57,.51)
    renewed=eligible & (rng.random(contract_count)<renewal_prob)
    contracts=pd.DataFrame({"contract_id":np.arange(1,contract_count+1),"enterprise_account_id":contract_accounts,"contract_tier_id":rng.choice([1,2],contract_count,p=[.67,.33]),"start_date":cstarts,"end_date":cends,"status":np.where(cends>END.normalize(),"active","expired"),"renewed_from_contract_id":np.nan,"lifecycle_refresh":rng.random(contract_count)<.18})
    # Renewal evidence is represented by successor rows where room exists.
    source_ids=contracts.loc[renewed,"contract_id"].to_numpy()[:max(0,contract_count//5)]
    if len(source_ids):
        base=contracts.set_index("contract_id").loc[source_ids]
        successors=base.copy(); successors["contract_id"]=np.arange(contract_count+1,contract_count+1+len(base)); successors["start_date"]=base.end_date.to_numpy(); successors["end_date"]=successors.start_date+pd.to_timedelta(365,unit="D"); successors["status"]="active"; successors["renewed_from_contract_id"]=source_ids
        contracts=pd.concat([contracts,successors.reset_index(drop=True)],ignore_index=True)
    ent_rows=[]
    for c in contracts.itertuples(index=False):
        ent_rows.extend([(c.contract_id,"support_response_hours","2" if c.contract_tier_id==2 else "8"),(c.contract_id,"reserved_inventory","yes" if c.contract_tier_id==2 else "no")])
    entitlements=pd.DataFrame(ent_rows,columns=["contract_id","entitlement_name","entitlement_value"])
    return plans,memberships,billing,tiers,contracts,entitlements


def build_operations(rng: np.random.Generator, orders: pd.DataFrame, items: pd.DataFrame, products: pd.DataFrame, accounts: pd.DataFrame):
    warehouses=pd.DataFrame([(1,"East Hub","East",260,28),(2,"Central Hub","Central",230,24),(3,"West Hub","West",190,20)],columns=["warehouse_id","warehouse_name","region","daily_order_capacity","daily_assembly_capacity"])
    inv_rows=[]
    for wid in warehouses.warehouse_id:
        for p in products.itertuples(index=False):
            base=int(rng.integers(2,65)) if not p.is_constrained else int(rng.integers(0,18))
            ent=int(rng.integers(0,24)) if p.category_id in (2,4,12,13) else int(rng.integers(0,8))
            reserved=int(rng.integers(0,max(1,ent+1)))
            inv_rows.append((wid,p.product_id,base,ent,reserved,int(max(2,base*.25))))
    inventory=pd.DataFrame(inv_rows,columns=["warehouse_id","product_id","consumer_on_hand","enterprise_on_hand","reserved_quantity","reorder_point"])
    reservation_count=12000; constrained=products.loc[products.is_constrained,"product_id"].to_numpy()
    q=rng.integers(1,12,reservation_count); used=np.floor(q*rng.choice([0,.25,.5,1.0],reservation_count,p=[.36,.18,.20,.26])).astype(int)
    reservations=pd.DataFrame({"reservation_id":np.arange(1,reservation_count+1),"enterprise_account_id":rng.choice(accounts.enterprise_account_id,reservation_count),"product_id":rng.choice(constrained,reservation_count),"warehouse_id":rng.choice([1,2,3],reservation_count),"reserved_at":random_dates(rng,reservation_count).normalize(),"quantity":q,"used_quantity":used})
    reservations["expires_at"]=reservations.reserved_at+pd.to_timedelta(rng.integers(14,91,reservation_count),unit="D")
    reservations["status"]=np.where(reservations.used_quantity==reservations.quantity,"used",np.where(reservations.expires_at<END.normalize(),"expired","active"))
    reservations=reservations[["reservation_id","enterprise_account_id","product_id","warehouse_id","reserved_at","expires_at","quantity","used_quantity","status"]]
    movement_count=50000
    movements=pd.DataFrame({"movement_id":np.arange(1,movement_count+1),"product_id":rng.choice(products.product_id,movement_count),"warehouse_id":rng.choice([1,2,3],movement_count),"movement_at":random_dates(rng,movement_count),"pool":rng.choice(["consumer","enterprise"],movement_count,p=[.72,.28]),"movement_type":rng.choice(["receipt","sale","reservation","release","adjustment"],movement_count,p=[.18,.44,.16,.13,.09]),"quantity":rng.choice(np.r_[np.arange(-8,0),np.arange(1,15)],movement_count),"reference_id":rng.integers(1,len(orders)+1,movement_count)})
    customer_order_count=orders.groupby("customer_id").order_id.transform("count").to_numpy()
    post=(orders.order_date>=ACQUISITION).to_numpy(); single=customer_order_count==1
    delayed=rng.random(len(orders))<np.where(single,.29,np.where(post,.135,.16))
    assembly=orders.segment.ne("consumer").to_numpy() | orders.order_id.isin(items.loc[items.product_id.isin(products.loc[products.is_configurable,"product_id"]),"order_id"]).to_numpy()
    promised=orders.order_date+pd.to_timedelta(np.where(assembly,5,3),unit="D")
    shipped=orders.order_date+pd.to_timedelta(rng.integers(1,5,len(orders))+delayed*rng.integers(2,8,len(orders)),unit="D")
    delivered=shipped+pd.to_timedelta(rng.integers(1,5,len(orders)),unit="D")
    reasons=np.where(delayed,rng.choice(["inventory_stockout","assembly_backlog","carrier_delay","allocation_hold"],len(orders),p=[.38,.29,.18,.15]),None)
    fulfillment=pd.DataFrame({"fulfillment_id":orders.order_id,"order_id":orders.order_id,"picked_at":orders.order_date+pd.to_timedelta(12,unit="h"),"packed_at":orders.order_date+pd.to_timedelta(30,unit="h"),"shipped_at":shipped,"promised_at":promised,"delivered_at":delivered,"assembly_required":assembly,"delay_reason":reasons,"fulfilled_on_time":~delayed})
    shipments=pd.DataFrame({"shipment_id":orders.order_id,"fulfillment_id":orders.order_id,"carrier":rng.choice(["UPS","FedEx","USPS"],len(orders),p=[.48,.39,.13]),"service_level":rng.choice(["ground","two_day","priority"],len(orders),p=[.68,.23,.09]),"tracking_number":[f"SYN{x:012d}" for x in orders.order_id],"shipping_cost":orders.fulfillment_cost*.78})
    protection_items=items.loc[items.order_id.isin(orders.loc[orders.segment=="consumer","order_id"])].sample(frac=.085,random_state=17)
    protection=pd.DataFrame({"protection_plan_id":np.arange(1,len(protection_items)+1),"order_item_id":protection_items.order_item_id.to_numpy(),"coverage_months":rng.choice([12,24,36],len(protection_items),p=[.22,.55,.23]),"plan_revenue":np.maximum(19,protection_items.unit_price.to_numpy()*.075),"expected_cost":np.maximum(6,protection_items.unit_price.to_numpy()*.025)})
    support_n=12000
    support_orders=rng.choice(orders.order_id,support_n)
    support_customer=pd.Series(orders.customer_id.to_numpy(),index=orders.order_id).loc[support_orders].to_numpy()
    support_open=pd.Series(orders.order_date.to_numpy(),index=orders.order_id).loc[support_orders].to_numpy()+pd.to_timedelta(rng.integers(2,100,support_n),unit="D")
    support=pd.DataFrame({"support_event_id":np.arange(1,support_n+1),"customer_id":support_customer,"order_id":support_orders,"opened_at":support_open,"resolved_at":support_open+pd.to_timedelta(rng.integers(2,96,support_n),unit="h"),"event_type":rng.choice(["technical","delivery","compatibility","account"],support_n),"estimated_cost":rng.uniform(8,95,support_n),"satisfaction_score":rng.choice([1,2,3,4,5],support_n,p=[.08,.12,.22,.35,.23])})
    return warehouses,inventory,reservations,movements,fulfillment,shipments,protection,support


def build_enterprise_funnel(rng: np.random.Generator, accounts: pd.DataFrame, products: pd.DataFrame, orders: pd.DataFrame):
    n=3500; created=random_dates(rng,n,START,END-pd.Timedelta(days=45)).normalize(); qualified=created+pd.to_timedelta(rng.integers(2,18,n),unit="D")
    reaches_quote=rng.random(n)<.72; quoted=pd.Series(pd.NaT,index=np.arange(n),dtype="datetime64[ns]"); quoted.loc[reaches_quote]=qualified[reaches_quote]+pd.to_timedelta(rng.integers(5,46,reaches_quote.sum()),unit="D")
    reaches_neg=reaches_quote & (rng.random(n)<.69); negotiation=pd.Series(pd.NaT,index=np.arange(n),dtype="datetime64[ns]"); negotiation.loc[reaches_neg]=quoted.loc[reaches_neg]+pd.to_timedelta(rng.integers(4,38,reaches_neg.sum()),unit="D")
    won=reaches_neg & (rng.random(n)<.58); won_at=pd.Series(pd.NaT,index=np.arange(n),dtype="datetime64[ns]"); won_at.loc[won]=negotiation.loc[won]+pd.to_timedelta(rng.integers(5,52,won.sum()),unit="D")
    lost_at=pd.Series(pd.NaT,index=np.arange(n),dtype="datetime64[ns]"); lost=~won & (rng.random(n)<.55); lost_at.loc[lost]=qualified[lost]+pd.to_timedelta(rng.integers(20,120,lost.sum()),unit="D")
    stage=np.where(won,"won",np.where(reaches_neg,"negotiation",np.where(reaches_quote,"quoted","qualified")))
    opps=pd.DataFrame({"opportunity_id":np.arange(1,n+1),"enterprise_account_id":rng.choice(accounts.enterprise_account_id,n),"created_at":created,"qualified_at":qualified,"quoted_at":quoted,"negotiation_at":negotiation,"won_at":won_at,"lost_at":lost_at,"stage":stage,"estimated_value":np.exp(rng.normal(np.log(18000),1.0,n)),"owner_team":rng.choice(["East Enterprise","Central Enterprise","West Enterprise"],n)})
    quote_opp=opps.loc[reaches_quote].copy(); qn=len(quote_opp); accepted_orders=orders.loc[orders.order_method=="quote","order_id"].to_numpy()
    accepted=np.full(qn,np.nan); winmask=quote_opp.stage.eq("won").to_numpy(); accepted[winmask]=rng.choice(accepted_orders,winmask.sum())
    quotes=pd.DataFrame({"quote_id":np.arange(1,qn+1),"opportunity_id":quote_opp.opportunity_id.to_numpy(),"quote_date":quote_opp.quoted_at.to_numpy(),"expiration_date":quote_opp.quoted_at.to_numpy()+pd.to_timedelta(45,unit="D"),"quote_status":np.where(winmask,"accepted",np.where(quote_opp.lost_at.notna(),"rejected","open")),"quoted_amount":quote_opp.estimated_value.to_numpy()*rng.uniform(.92,1.08,qn),"accepted_order_id":accepted})
    qitems=[]; qid=1; enterprise_products=products.loc[products.category_id.isin([2,4,9,12,13]),"product_id"].to_numpy()
    for q in quotes.itertuples(index=False):
        for _ in range(int(rng.integers(1,4))):
            pid=int(rng.choice(enterprise_products)); price=float(products.loc[products.product_id==pid,"list_price"].iloc[0]); qty=int(rng.integers(1,10)); qitems.append((qid,q.quote_id,pid,qty,price,"Synthetic enterprise configuration")); qid+=1
    quote_items=pd.DataFrame(qitems,columns=["quote_item_id","quote_id","product_id","quantity","unit_price","configuration_notes"])
    return opps,quotes,quote_items


def build_configuration(rng: np.random.Generator, products: pd.DataFrame):
    configs=pd.DataFrame([(1,"Creator Pro","consumer"),(2,"Gaming Elite","consumer"),(3,"Compute Studio","consumer"),(4,"SMB Standard Workstation","smb"),(5,"Enterprise GPU Compute Node","large_enterprise"),(6,"Enterprise Memory Server","large_enterprise")],columns=["configuration_id","configuration_name","segment"])
    system_ids=products.loc[products.category_id.isin([10,11,12,13]),"product_id"].to_numpy(); configs["base_product_id"]=rng.choice(system_ids,len(configs),replace=False)
    roles={"cpu":1,"motherboard":3,"ram":4,"gpu":2,"power_supply":6,"cooling":7,"chassis":8}; components=[]
    for c in configs.itertuples(index=False):
        for role,cid in roles.items():
            pool=products.loc[products.category_id==cid,"product_id"].to_numpy()
            if len(pool): components.append((c.configuration_id,int(rng.choice(pool)),role,1))
    comp_df=pd.DataFrame(components,columns=["configuration_id","component_product_id","component_role","quantity"])
    compat=[]
    for cid1,cid2,rule in [(1,3,"socket"),(3,4,"memory_type"),(2,6,"wattage"),(3,8,"form_factor")]:
        a=products.loc[products.category_id==cid1,"product_id"].to_numpy(); b=products.loc[products.category_id==cid2,"product_id"].to_numpy()
        for _ in range(min(35,len(a)*len(b))):
            compat.append((int(rng.choice(a)),int(rng.choice(b)),rule))
    compat_df=pd.DataFrame(compat,columns=["product_id","compatible_product_id","rule_type"]).drop_duplicates()
    return configs,comp_df,compat_df


def build_marketing(rng: np.random.Generator, channels: pd.DataFrame):
    months=pd.date_range(START.normalize(),END.normalize(),freq="MS"); rows=[]
    for month in months:
        for c in channels.itertuples(index=False):
            base={1:0,2:12000,3:125000,4:68000,5:92000,6:18000,7:9000}[c.channel_id]
            spend=max(0,float(rng.normal(base,base*.08 if base else 0)))
            clicks=int(spend/max(0.5,{1:1,2:1.1,3:2.9,4:2.2,5:1.8,6:.7,7:.9}[c.channel_id])) if spend else 0
            rows.append((month.date(),c.channel_id,spend,clicks*int(rng.integers(12,35)),clicks))
    return pd.DataFrame(rows,columns=["spend_month","channel_id","spend_amount","impressions","clicks"])


def main() -> None:
    parser=argparse.ArgumentParser(); parser.add_argument("--seed",type=int,default=314159); parser.add_argument("--customers",type=int,default=30000); parser.add_argument("--orders",type=int,default=100000); parser.add_argument("--products",type=int,default=180); args=parser.parse_args()
    logging.basicConfig(level=logging.INFO,format="%(message)s")
    if args.customers<1000 or args.orders<2000 or not 100<=args.products<=250: raise ValueError("Use >=1,000 customers, >=2,000 orders, and 100-250 products")
    rng=np.random.default_rng(args.seed)
    cats,products=build_reference(rng,args.products); customers,profiles,accounts,contacts,addresses=build_customers(rng,args.customers)
    channels,sessions,orders,items,payments=build_sessions_and_orders(rng,customers,products,args.orders)
    events=build_funnel(rng,sessions,products)
    plans,memberships,billing,tiers,contracts,entitlements=build_recurring(rng,customers,accounts)
    warehouses,inventory,reservations,movements,fulfillment,shipments,protection,support=build_operations(rng,orders,items,products,accounts)
    opps,quotes,quote_items=build_enterprise_funnel(rng,accounts,products,orders)
    configs,config_components,compat=build_configuration(rng,products); marketing=build_marketing(rng,channels)
    tables={"acquisition_channels":channels,"product_categories":cats,"products":products,"product_compatibility":compat,"system_configurations":configs,"system_configuration_components":config_components,"enterprise_accounts":accounts,"customers":customers,"consumer_profiles":profiles,"enterprise_contacts":contacts,"customer_addresses":addresses,"warehouses":warehouses,"inventory":inventory,"marketing_spend":marketing,"website_sessions":sessions,"funnel_events":events,"orders":orders,"order_items":items,"payments":payments,"membership_plans":plans,"consumer_memberships":memberships,"membership_billing_events":billing,"protection_plans":protection,"contract_tiers":tiers,"enterprise_contracts":contracts,"contract_entitlements":entitlements,"enterprise_opportunities":opps,"quotes":quotes,"quote_items":quote_items,"inventory_reservations":reservations,"inventory_movements":movements,"fulfillment_records":fulfillment,"shipments":shipments,"support_events":support}
    for name,df in tables.items(): write(df,name)
    calibration_path=ROOT/"data"/"processed"/"reference_calibration.json"
    manifest={"seed":args.seed,"analysis_start":str(START.date()),"analysis_end":str(END.date()),"acquisition_date":str(ACQUISITION.date()),"table_count":len(tables),"row_counts":{k:int(len(v)) for k,v in tables.items()},"synthetic":True,"reference_calibration_used":calibration_path.exists()}
    (OUT/"generation_manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    LOG.info("Generated %s rows across %d tables",f"{sum(manifest['row_counts'].values()):,}",len(tables))


if __name__ == "__main__":
    try: main()
    except Exception:
        LOG.exception("Synthetic data generation failed")
        raise
