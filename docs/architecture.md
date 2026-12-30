# Architecture and data model

Commerce Warehouse Lab demonstrates a reproducible local batch pipeline in Python and SQLite. All orders and products are generated for the demonstration. It is not a production-ready accounting system.

## Data model

```mermaid
erDiagram
  DIM_PRODUCT ||--o{ FACT_ORDER : categorizes
  DIM_PRODUCT {
    text product_id PK
    text category
  }
  FACT_ORDER {
    text order_id PK
    text order_date
    text product_id FK
    int units
    int unit_price_cents
    int unit_cost_cents
  }
  LOAD_AUDIT {
    text sha256 PK
    int loaded_rows
    int inserted_rows
    text loaded_at
  }
```

The ledger is a batch-level control table, deliberately disconnected from the fact grain; it cannot trace a fact to a specific source file. Each order ID is one immutable product observation. No line-item, customer, tax or return model is included.

## Ingestion contract

1. Read the source bytes once. Hash and parse the same snapshot with UTF-8/BOM support.
2. Validate the header, row widths, unique order IDs, product/category values, ISO dates and bounded positive quantities/nonnegative prices and costs.
3. Start an immediate SQLite transaction. If the hash is in the ledger, roll back and return an exact replay status.
4. Insert new product and order keys. An existing order with identical fields is acceptable; a conflicting historical value or category aborts the transaction.
5. Insert the batch hash, accepted input row count, inserted fact count and completion timestamp. Commit all changes atomically.

## Read-only reconciliation

The audit command reads a consistent SQLite snapshot (one read transaction). Fact count must equal the sum of inserted rows in the committed ledger, assuming the warehouse is write-only through the loader. It checks SQLite integrity, foreign keys, SHA-256 formatting and nonnegative ledger counters with inserted <= loaded. It intentionally does not repair inconsistencies. External modifications, unsupported corrections and deleting rows can violate these assumptions.

Use the JSON output and non-zero exit status as an operational smoke check. Overlapping batches can have fewer inserted rows than accepted input rows; an identical hash replay doesn't add a ledger record. An invalid ledger count produces null aggregate counts rather than misleading totals.

## Analytics and BI

Monthly revenue and direct cost are summed in integer cents. Gross profit is revenue minus direct modeled cost. Gross margin is gross profit divided by revenue; zero revenue produces null. Power BI can use exported fact/dimension CSVs with a single-direction relationship and the provided DAX examples. The SQL results are a separate reference, not a second fact table to join.

## Extending the lab

Useful future features include an explicit correction workflow, per-order batch lineage, streaming validation, testable currency handling and structured rejection reporting. Keep changes compatible with existing demo databases or document a migration. Avoid production claims; Power BI Desktop has not been used to validate the source recipe.
