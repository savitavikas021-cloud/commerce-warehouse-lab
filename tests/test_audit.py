"""Reconciliation, stable snapshot and CLI contract tests."""
import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from warehouse import REQUIRED, audit, ingest


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / "warehouse.db"

    def source(self, name, *orders):
        path = self.root / name
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(REQUIRED)
            writer.writerows(
                (order, "2026-01-03", "P1", "Home", 2, 500, 300)
                for order in orders
            )
        return path

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(Path(__file__).resolve().parents[1] / "warehouse.py"),
             "--db", str(self.db), *args],
            capture_output=True, text=True,
        )

    def test_reconciles_overlapping_batches_and_exact_replay(self):
        first = self.source("a.csv", "A1")
        second = self.source("b.csv", "A1", "A2")
        ingest(self.db, first)
        ingest(self.db, second)
        ingest(self.db, first)
        report = audit(self.db)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["fact_rows"], 2)
        self.assertEqual(report["committed_batches"], 2)
        self.assertEqual(report["ledger_loaded_rows"], 3)
        self.assertEqual(report["ledger_inserted_rows"], 2)
        self.assertEqual(report["ledger_existing_rows"], 1)
        self.assertTrue(all(report["checks"].values()))
        self.assertEqual({b["sha256"] for b in report["batches"]},
                         {hashlib.sha256(first.read_bytes()).hexdigest(),
                          hashlib.sha256(second.read_bytes()).hexdigest()})

    def test_empty_batch(self):
        ingest(self.db, self.source("empty.csv"))
        report = audit(self.db)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["fact_rows"], 0)
        self.assertEqual(report["committed_batches"], 1)

    def test_cli_mismatch_reports_missing_fact(self):
        ingest(self.db, self.source("a.csv", "A1"))
        with sqlite3.connect(self.db) as con:
            con.execute("DELETE FROM fact_order")
        result = self.cli("audit")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertFalse(report["checks"]["fact_count_matches"])
        self.assertEqual(report["status"], "mismatch")

    def test_invalid_ledger_count(self):
        ingest(self.db, self.source("a.csv", "A1"))
        with sqlite3.connect(self.db) as con:
            con.execute("UPDATE load_audit SET loaded_rows = 'broken'")
        report = audit(self.db)
        self.assertEqual(report["status"], "mismatch")
        self.assertFalse(report["checks"]["ledger_valid"])
        self.assertIsNone(report["ledger_loaded_rows"])

    def test_orphan_detected(self):
        ingest(self.db, self.source("a.csv", "A1"))
        with sqlite3.connect(self.db) as con:
            con.execute("DELETE FROM dim_product")
        report = audit(self.db)
        self.assertEqual(report["status"], "mismatch")
        self.assertEqual(report["foreign_key_violations"], 1)
        self.assertFalse(report["checks"]["foreign_keys_ok"])

    def test_cli_missing_db_does_not_create_it(self):
        result = self.cli("audit")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.db.exists())

    def test_cli_read_only_success(self):
        ingest(self.db, self.source("a.csv", "A1"))
        before = self.db.read_bytes()
        result = self.cli("audit")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "ok")
        self.assertEqual(self.db.read_bytes(), before)

    def test_ingestion_uses_single_byte_snapshot(self):
        source = self.source("a.csv", "A1")
        original = source.read_bytes()
        replacement = self.source("b.csv", "B1").read_bytes()
        read_bytes = Path.read_bytes
        calls = []

        def read_and_replace(path):
            data = read_bytes(path)
            if path == source:
                calls.append(path)
                path.write_bytes(replacement)
            return data

        with patch.object(Path, "read_bytes", read_and_replace):
            ingest(self.db, source)
        self.assertEqual(calls, [source])
        self.assertEqual(audit(self.db)["batches"][0]["sha256"],
                         hashlib.sha256(original).hexdigest())
        with sqlite3.connect(self.db) as con:
            self.assertEqual(con.execute("SELECT order_id FROM fact_order").fetchall(),
                             [("A1",)])
