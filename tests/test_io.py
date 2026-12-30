"""Regression tests for malformed inputs and read-only exports."""
import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from warehouse import REQUIRED, export, ingest


class WarehouseIOTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "warehouse.db"
        self.source = Path(tmp.name) / "orders.csv"

    def test_missing_database_is_not_created_by_export(self):
        with self.assertRaises(sqlite3.OperationalError):
            export(self.db, self.db.parent / "out")
        self.assertFalse(self.db.exists())

    def test_unclosed_quote_in_final_amount(self):
        self.source.write_text(",".join(REQUIRED) + '\nA,2026-01-03,P,Home,2,500,"300')
        with self.assertRaises((csv.Error, ValueError)):
            ingest(self.db, self.source)
        self.assertFalse(self.db.exists())

    def test_reject_python_numeric_separators(self):
        self.source.write_text(",".join(REQUIRED) + "\nA,2026-01-03,P,Home,2,5_00,300\n")
        with self.assertRaises(ValueError):
            ingest(self.db, self.source)
        self.assertFalse(self.db.exists())
