# Commerce Warehouse Lab
A small, local, reproducible example of a retail analytics pipeline designed for learners and BI teams who want to understand reliable incremental loading without a cloud subscription.

## What it demonstrates
- Python CSV validation, typed dates and integer monetary amounts
- SQLite product dimension and order fact, foreign keys, batch transactions and load audit
- Idempotency at the file-hash and order-key levels; conflicting historical updates are rejected
- SQL category/month reporting, weighted gross margins and zero-denominator handling
- BI-ready exports and an optional Power BI report recipe using DAX

Every record is fictional and reproducibly generated. No employer data, systems, pricing or internal implementation were used. This is a new AI-assisted starter implementation for learning and independent maintainer review; it does not claim production adoption or external contributors.

## Quick start
Requires Python 3.10+ and its standard library; no paid services or API keys.
```bash
python generate_demo.py
python warehouse.py --db warehouse.sqlite load demo/orders_2026_01.csv
python warehouse.py --db warehouse.sqlite load demo/orders_2026_02.csv
python warehouse.py --db warehouse.sqlite load demo/orders_2026_01.csv
python warehouse.py --db warehouse.sqlite export output
python -m unittest discover -s tests -v
```
The first two loads each insert 120 orders; the repeated first batch is skipped. Export creates fact, dimension and aggregated monthly/category CSVs. This is a sample single-currency, one-order-per-ID schema, not a production ERP. It assumes positive units and immutable order IDs; returns, tax, multi-currency, slowly changing dimensions and historical corrections are not implemented. Files are read into memory and the hash reads the source twice, so use immutable input files; SQL calculations are intended for modest-sized demo datasets (large aggregations can exceed integer bounds). Generic business profit here is revenue minus stated cost, not full accounting profit. No cloud or Power BI runtime test was performed.

## Folder structure
`warehouse.py`: ingestion and export | `generate_demo.py`: synthetic fixture | `sql/`: reporting query | `tests/`: tests | `powerbi/`: BI model instructions.

## Contributions
Review the tests and open a focused issue or pull request if you identify a real gap. Suggested next steps: line-item grain, correction history, file streaming and multi-currency with separate currency dimensions. See CONTRIBUTING.md.
