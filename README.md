# Commerce Warehouse Lab

[![Python tests](https://github.com/savitavikas021-cloud/commerce-warehouse-lab/actions/workflows/tests.yml/badge.svg)](https://github.com/savitavikas021-cloud/commerce-warehouse-lab/actions/workflows/tests.yml)

**Local-first retail data engineering reference project · MIT licensed**

A small, local, reproducible example of a retail analytics pipeline designed for learners and BI teams who want to understand reliable incremental loading without a cloud subscription.

## What it demonstrates
- Python CSV validation, typed dates and integer monetary amounts
- SQLite product dimension and order fact, foreign keys, batch transactions and load audit
- Idempotency at the file-hash and order-key levels; conflicting historical updates are rejected
- SQL category/month reporting, weighted gross margins and zero-denominator handling
- Read-only JSON audit with batch ledger, row-count reconciliation and integrity checks
- BI-ready exports and an optional Power BI report recipe using DAX

Every record is fictional and reproducibly generated. No employer data, systems, pricing or internal implementation were used. This is a new AI-assisted starter implementation for learning and independent maintainer review; it does not claim production adoption or external contributors.

## Architecture

```mermaid
flowchart LR
    A["Synthetic CSV batches"] --> B["Byte snapshot + SHA-256"]
    B --> C["CSV validation"]
    C --> D["Atomic SQLite transaction"]
    D --> E[("dim_product")]
    D --> F[("fact_order")]
    D --> G[("load_audit")]
    E --> H["SQL aggregation"]
    F --> H
    H --> I["Monthly/category CSV"]
    E --> J["Dimension/fact exports"]
    F --> J
    J --> K["Power BI recipe"]
    G --> L["Read-only reconciliation"]
    F --> L
    E --> L
    L --> M["JSON audit + exit status"]
```

See [Architecture and data model](docs/architecture.md) for the transaction boundaries, schema and known limits.

## Quick start
Requires Python 3.10+ and its standard library; no paid services or API keys.
```bash
python generate_demo.py
python warehouse.py --db warehouse.sqlite load demo/orders_2026_01.csv
python warehouse.py --db warehouse.sqlite load demo/orders_2026_02.csv
python warehouse.py --db warehouse.sqlite load demo/orders_2026_01.csv
python warehouse.py --db warehouse.sqlite audit
python warehouse.py --db warehouse.sqlite export output
python -m unittest discover -s tests -v
```
The first two loads each insert 120 orders; the repeated first batch is skipped. Audit should report 240 facts, two committed batches and all four checks true. Export creates fact, dimension and aggregated monthly/category CSVs. This is a sample single-currency, one-order-per-ID schema, not a production ERP. It assumes positive units and immutable order IDs; returns, tax, multi-currency, slowly changing dimensions and historical corrections are not implemented. Files are read into memory once per ingestion, and the same byte snapshot is used for parsing and hashing. Do not edit files during the initial read; SQL calculations are intended for modest-sized demo datasets (large aggregations can exceed integer bounds). Generic business profit here is revenue minus stated cost, not full accounting profit. No cloud or Power BI runtime test was performed.

Units and amounts in cents must contain ASCII digits only. The loader rejects malformed quoted fields before writing a batch. Export opens an existing database read-only and uses a single SQLite snapshot for all three CSVs.

## Audit command

```bash
python warehouse.py --db warehouse.sqlite audit
```

The command opens an existing database read-only and reports committed batch hashes, accepted input counts, inserted facts, rows already present in overlapping batches and integrity results. An exact file replay is skipped and does not create another ledger row. A distinct file containing previously loaded orders records its accepted rows but counts only new facts as inserted.

- Exit 0: SQLite integrity, foreign keys, batch ledger and fact count all reconcile.
- Exit 1: a completed reconciliation found an inconsistency; inspect the JSON checks.
- Exit 2: invalid arguments, inaccessible/missing database, or SQLite/read error.

A successful count reconciliation does **not** prove source completeness or field-level accuracy. No attempted or failed batches are recorded, and the command does not detect same-count changes to facts.

## Folder structure
`warehouse.py`: ingestion and export | `generate_demo.py`: synthetic fixture | `sql/`: reporting query | `tests/`: tests | `powerbi/`: BI model instructions | `docs/`: architecture and data model. See [CHANGELOG.md](CHANGELOG.md) for release history.

## Contributions
Review the tests and open a focused issue or pull request if you identify a real gap. Suggested next steps: line-item grain, correction history, file streaming and multi-currency with separate currency dimensions. See CONTRIBUTING.md.
