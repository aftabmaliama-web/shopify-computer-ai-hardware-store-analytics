# External reference data usage

The project remains a synthetic merchant case. Four user-provided downloads are used only to calibrate fields, ranges, and analytical methods:

| Download | Portfolio use | Raw records published? |
|---|---|---|
| PC-parts CSV archive | Catalog attribute names, category coverage, and aggregate price bands | No |
| Retailrocket clickstream archive | Event vocabulary and aggregate view/cart/transaction proportions | No |
| Online Retail II workbook | Cohort, repeat-purchase, and basket-analysis methodology reference | No |
| Shopify inventory template | Column naming and mapping among incoming, unavailable, committed, available, and on-hand inventory | No |

`src/generate_data/calibrate_reference_data.py` reads the downloads in place and writes only non-identifying aggregates to `data/processed/reference_calibration.json`. Customer IDs, visitor IDs, transaction IDs, invoice numbers, product records, and sample inventory values are not copied into the generated merchant data.

The PC catalog includes broader peripheral coverage than this case needs. The synthetic catalog therefore caps accessories and peripherals so that they support attachment-rate and cross-sell analysis without dominating the 180-product catalog.
