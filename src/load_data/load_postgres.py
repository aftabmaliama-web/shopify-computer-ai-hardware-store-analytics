"""Load generated CSVs into PostgreSQL using COPY in dependency order."""
from __future__ import annotations
import os
from pathlib import Path
import psycopg

ROOT=Path(__file__).resolve().parents[2]
ORDER=["acquisition_channels","product_categories","products","product_compatibility","system_configurations","system_configuration_components","enterprise_accounts","customers","consumer_profiles","enterprise_contacts","customer_addresses","warehouses","inventory","marketing_spend","website_sessions","orders","funnel_events","order_items","payments","membership_plans","consumer_memberships","membership_billing_events","protection_plans","contract_tiers","enterprise_contracts","contract_entitlements","enterprise_opportunities","quotes","quote_items","inventory_reservations","inventory_movements","fulfillment_records","shipments","support_events"]

def main():
    password=os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError("Set POSTGRES_PASSWORD before loading PostgreSQL.")
    conninfo=f"host={os.getenv('POSTGRES_HOST','localhost')} port={os.getenv('POSTGRES_PORT','5432')} dbname={os.getenv('POSTGRES_DB','merchant_analytics')} user={os.getenv('POSTGRES_USER','merchant')} password={password}"
    with psycopg.connect(conninfo) as conn:
        for table in ORDER:
            path=ROOT/"data"/"generated"/f"{table}.csv"
            if not path.exists(): raise FileNotFoundError(path)
            with conn.cursor() as cur, path.open("r",encoding="utf-8") as fh:
                header=fh.readline().strip()
                with cur.copy(f"COPY operational.{table} ({header}) FROM STDIN WITH (FORMAT CSV, HEADER FALSE, NULL '')") as copy:
                    while chunk:=fh.read(1024*1024): copy.write(chunk)
        conn.commit()

if __name__=="__main__": main()
