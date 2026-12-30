"""Small repeatable batch warehouse for synthetic retail orders."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
REQUIRED = ("order_id", "order_date", "product_id", "category", "units", "unit_price_cents", "unit_cost_cents")

SCHEMA = """
CREATE TABLE IF NOT EXISTS dim_product(
  product_id TEXT PRIMARY KEY, category TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fact_order(
  order_id TEXT PRIMARY KEY, order_date TEXT NOT NULL,
  product_id TEXT NOT NULL REFERENCES dim_product(product_id),
  units INTEGER NOT NULL CHECK(units > 0),
  unit_price_cents INTEGER NOT NULL CHECK(unit_price_cents >= 0),
  unit_cost_cents INTEGER NOT NULL CHECK(unit_cost_cents >= 0)
);
CREATE TABLE IF NOT EXISTS load_audit(
  sha256 TEXT PRIMARY KEY, loaded_rows INTEGER NOT NULL, inserted_rows INTEGER NOT NULL,
  loaded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def read_orders(source: Path) -> list[tuple]:
    with source.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != list(REQUIRED):
            raise ValueError(f"CSV headers must be exactly {', '.join(REQUIRED)}")
        rows = []
        seen = set()
        for line, row in enumerate(reader, 2):
            try:
                if None in row or any(row[k] is None for k in REQUIRED):
                    raise ValueError("wrong number of fields")
                order_id, product_id, category = (row[k].strip() for k in ("order_id", "product_id", "category"))
                if not all((order_id, product_id, category)) or order_id in seen:
                    raise ValueError("blank key/category or repeated order ID in file")
                parsed_date = date.fromisoformat(row["order_date"])
                if row["order_date"] != parsed_date.isoformat():
                    raise ValueError("date must have YYYY-MM-DD format")
                units, price, cost = (int(row[k]) for k in ("units", "unit_price_cents", "unit_cost_cents"))
                if units <= 0 or price < 0 or cost < 0:
                    raise ValueError("invalid units or amounts")
                if any(n > 1_000_000_000 for n in (units, price, cost)):
                    raise ValueError("value exceeds demo bounds")
                seen.add(order_id)
                rows.append((order_id, parsed_date.isoformat(), product_id, category, units, price, cost))
            except (ValueError, KeyError) as error:
                raise ValueError(f"Invalid record at line {line}: {error}") from None
        return rows


def connect(db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(db)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def ingest(db: Path, source: Path) -> dict:
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    rows = read_orders(source)
    con = connect(db)
    try:
        # Begin explicitly: the audit and all dimension/fact changes are atomic.
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT 1 FROM load_audit WHERE sha256 = ?", (digest,)).fetchone():
            con.rollback()
            return {"status": "already_loaded", "rows": len(rows), "inserted": 0}
        inserted = 0
        for order, day, product, category, units, price, cost in rows:
            existing_category = con.execute("SELECT category FROM dim_product WHERE product_id=?", (product,)).fetchone()
            if existing_category is not None and existing_category[0] != category:
                raise ValueError("conflicting category for existing product")
            con.execute("INSERT OR IGNORE INTO dim_product VALUES (?,?)", (product, category))
            existing = con.execute("SELECT order_date, product_id, units, unit_price_cents, unit_cost_cents FROM fact_order WHERE order_id=?", (order,)).fetchone()
            values = (day, product, units, price, cost)
            if existing is not None and existing != values:
                raise ValueError("conflicting change to an existing order; corrections require separate workflow")
            if existing is None:
                con.execute("INSERT INTO fact_order VALUES (?,?,?,?,?,?)", (order, *values))
                inserted += 1
        con.execute("INSERT INTO load_audit(sha256,loaded_rows,inserted_rows) VALUES (?,?,?)", (digest, len(rows), inserted))
        con.commit()
        return {"status": "loaded", "rows": len(rows), "inserted": inserted}
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def export(db: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db) as con:
        for name in ("monthly_commerce", "fact_order", "dim_product"):
            query = (ROOT / "sql" / "monthly_commerce.sql").read_text() if name == "monthly_commerce" else f"SELECT * FROM {name} ORDER BY 1"
            cursor = con.execute(query)
            with (out / f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow([d[0] for d in cursor.description])
                writer.writerows(cursor)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("warehouse.sqlite"))
    sub = parser.add_subparsers(dest="command", required=True)
    load = sub.add_parser("load")
    load.add_argument("source", type=Path)
    exp = sub.add_parser("export")
    exp.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "load":
            print(json.dumps(ingest(args.db, args.source)))
        else:
            export(args.db, args.out)
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    main()
