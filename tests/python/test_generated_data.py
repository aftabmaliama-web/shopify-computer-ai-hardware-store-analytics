import json
import unittest
from pathlib import Path

import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
DATA=ROOT/"data"/"generated"


class GeneratedDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((DATA/"generation_manifest.json").read_text(encoding="utf-8"))

    def test_disclosure_and_scale(self):
        self.assertTrue(self.manifest["synthetic"])
        self.assertTrue(self.manifest["reference_calibration_used"])
        self.assertEqual(self.manifest["row_counts"]["customers"],30000)
        self.assertEqual(self.manifest["row_counts"]["orders"],100000)
        self.assertTrue(100<=self.manifest["row_counts"]["products"]<=250)

    def test_order_item_relationship(self):
        orders=set(pd.read_csv(DATA/"orders.csv",usecols=["order_id"]).order_id)
        item_orders=set(pd.read_csv(DATA/"order_items.csv",usecols=["order_id"]).order_id)
        self.assertTrue(item_orders.issubset(orders))

    def test_revenue_mix(self):
        orders=pd.read_csv(DATA/"orders.csv",usecols=["segment","product_revenue"])
        mix=orders.groupby("segment").product_revenue.sum()/orders.product_revenue.sum()
        self.assertAlmostEqual(mix["consumer"],.55,places=4)
        self.assertAlmostEqual(mix["smb"],.25,places=4)
        self.assertAlmostEqual(mix["large_enterprise"],.20,places=4)


if __name__=="__main__": unittest.main()
