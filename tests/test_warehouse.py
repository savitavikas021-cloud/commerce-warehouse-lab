import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path
from warehouse import ingest, export, REQUIRED

class WarehouseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / "warehouse.db"
    def source(self, name, rows):
        path = self.root / name
        with path.open("w", newline="") as f:
            w = csv.writer(f); w.writerow(REQUIRED); w.writerows(rows)
        return path
    def row(self, order="A1", product="P1", category="Home", units=2, price=500, cost=300):
        return [order,"2026-01-03",product,category,units,price,cost]
    def test_load_and_replay(self):
        path = self.source("a.csv", [self.row()])
        self.assertEqual(ingest(self.db,path)["inserted"],1)
        self.assertEqual(ingest(self.db,path)["status"],"already_loaded")
        path2 = self.source("b.csv", [self.row(),self.row(order="A2")])
        self.assertEqual(ingest(self.db,path2)["inserted"],1)
        with sqlite3.connect(self.db) as con:
            self.assertEqual(con.execute("select count(*) from fact_order").fetchone()[0],2)
    def test_conflicting_order_rolls_back(self):
        ingest(self.db,self.source("a.csv", [self.row()]))
        with self.assertRaises(ValueError):
            ingest(self.db,self.source("b.csv", [self.row(order="A2"), self.row(price=123)]))
        with sqlite3.connect(self.db) as con:
            self.assertEqual(con.execute("select count(*) from fact_order").fetchone()[0],1)
            self.assertEqual(con.execute("select count(*) from load_audit").fetchone()[0],1)
    def test_category_conflict(self):
        ingest(self.db,self.source("a.csv", [self.row()]))
        with self.assertRaises(ValueError):
            ingest(self.db,self.source("b.csv", [self.row(order="A2", category="Garden")]))
    def test_bad_rows(self):
        for rows in ([self.row(units=0)], [self.row(),self.row()], [self.row(order="")]):
            with self.assertRaises(ValueError):
                ingest(self.db,self.source("bad.csv",rows))
    def test_metrics_and_zero_revenue(self):
        ingest(self.db,self.source("a.csv",[self.row(), self.row(order="A2",product="P2",category="Garden",price=0,cost=100)]))
        export(self.db,self.root/"out")
        with (self.root/"out/monthly_commerce.csv").open() as f:
            bycat={r["category"]:r for r in csv.DictReader(f)}
        self.assertEqual(bycat["Home"]["revenue_cents"],"1000")
        self.assertEqual(bycat["Home"]["gross_profit_cents"],"400")
        self.assertAlmostEqual(float(bycat["Home"]["gross_margin"]),0.4)
        self.assertEqual(bycat["Garden"]["gross_margin"],"")
