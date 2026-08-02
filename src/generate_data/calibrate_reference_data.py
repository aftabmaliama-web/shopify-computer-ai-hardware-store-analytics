"""Create non-identifying calibration statistics from user-provided public datasets.

Raw source records are never copied into the portfolio repository. The output contains
only aggregate price bands, event proportions, workbook metadata, and schema notes.
"""
from __future__ import annotations
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[2]
DOWNLOADS=Path.home()/"Downloads"
OUT=ROOT/"data"/"processed"/"reference_calibration.json"


def pc_parts():
    result={}; total=0
    with zipfile.ZipFile(DOWNLOADS/"csv.zip") as z:
        for name in z.namelist():
            if not name.endswith(".csv"): continue
            with z.open(name) as fh:
                df=pd.read_csv(fh,low_memory=False)
            category=Path(name).stem
            prices=pd.to_numeric(df.get("price"),errors="coerce").dropna()
            total+=len(df)
            result[category]={"rows":int(len(df)),"columns":list(df.columns),"priced_rows":int(len(prices))}
            if len(prices):
                result[category].update({"price_p10":float(prices.quantile(.10)),"price_median":float(prices.median()),"price_p90":float(prices.quantile(.90))})
    return {"source":"PC parts catalog CSV archive","total_rows":total,"categories":result}


def clickstream():
    counts=Counter(); rows=0; visitors=set(); transactions=0
    with zipfile.ZipFile(DOWNLOADS/"archive.zip") as z, z.open("events.csv") as fh:
        for chunk in pd.read_csv(fh,chunksize=400_000):
            counts.update(chunk.event.value_counts().to_dict()); rows+=len(chunk)
            visitors.update(chunk.visitorid.dropna().astype(int).unique().tolist())
            transactions+=int(chunk.transactionid.notna().sum())
    return {"source":"Retailrocket recommender-system clickstream","rows":rows,"unique_visitors":len(visitors),"event_counts":dict(counts),"transaction_rows":transactions,"event_share":{k:v/rows for k,v in counts.items()}}


def online_retail():
    with zipfile.ZipFile(DOWNLOADS/"online+retail+ii.zip") as outer:
        data=outer.read("online_retail_II.xlsx")
    wb=load_workbook(io.BytesIO(data),read_only=True,data_only=True)
    sheets=[]
    for ws in wb.worksheets:
        iterator=ws.iter_rows(values_only=True); header=next(iterator)
        sample=[]
        for _,row in zip(range(5000),iterator): sample.append(row)
        frame=pd.DataFrame(sample,columns=header)
        quantity=pd.to_numeric(frame.get("Quantity"),errors="coerce") if "Quantity" in frame else pd.Series(dtype=float)
        price=pd.to_numeric(frame.get("Price"),errors="coerce") if "Price" in frame else pd.Series(dtype=float)
        sheets.append({"sheet":ws.title,"reported_rows":ws.max_row,"columns":[str(x) for x in header],"sample_rows_reviewed":len(frame),"sample_positive_quantity_rate":float((quantity>0).mean()) if len(quantity) else None,"sample_median_unit_price":float(price[price>0].median()) if (price>0).any() else None})
    wb.close()
    return {"source":"UCI Online Retail II workbook","sheets":sheets,"usage":"cohort and repeat-purchase methodology reference only"}


def inventory_template():
    df=pd.read_csv(DOWNLOADS/"inventory_template.csv")
    return {"source":"Shopify inventory CSV template","rows":len(df),"columns":list(df.columns),"usage":"field-name and inventory-pool mapping reference; sample products excluded"}


def main():
    result={"synthetic_project_policy":"Aggregate calibration only; no raw customer, visitor, transaction, or product record is imported.","pc_parts":pc_parts(),"clickstream":clickstream(),"online_retail_ii":online_retail(),"inventory_template":inventory_template()}
    OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"Wrote aggregate calibration: {OUT}")


if __name__=="__main__": main()
