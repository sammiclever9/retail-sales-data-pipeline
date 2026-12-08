# Python-versus-SQL validation

## Initial invoice-coverage check

DuckDB summarized the verified Python invoice export,
results/merchandise_invoice_summary.csv.

This initial check validates SQL aggregation of the invoice table.
The later invoice and customer rebuild checks are documented below.

## Comparisons passed

The four-row SQL summary matched:

- A pandas aggregation of the same invoice table.
- The saved Python invoice customer-ID coverage export.

Comparisons checked exact values, including integer-pence totals.

## Verified results

| Document type | Customer ID | Documents | Source lines | Signed amount, pence |
|---|---|---:|---:|---:|
| Cancellation | Missing | 39 | 165 | -432085 |
| Cancellation | Valid | 3,383 | 8,539 | -47440333 |
| Positive order | Missing | 1,371 | 131,421 | 151036641 |
| Positive order | Valid | 18,402 | 396,340 | 876106665 |

Totals reconcile to:

- 23,195 invoice documents.
- 536,465 merchandise source lines.
- 979,270,888 pence (£9,792,708.88).

Missing customer IDs remain separate.
Cancellation documents are not counted as positive orders.
Exact repeated source rows remain included.

## Files

- SQL query: sql/invoice_coverage.sql
- Runner: scripts/02_duckdb_invoice_summary.py
- SQL result: sql_exports/invoice_coverage_sql.csv
- Comparison evidence: sql_exports/invoice_coverage_checks.csv

Both SQL exports passed read-back verification.
All six recorded checks passed. 

## Invoice rebuild from Parquet lines

DuckDB rebuilt the invoice table from
data/processed/merchandise_lines.parquet.

The input contains 536,465 eligible merchandise lines.
Exact repeated source rows remain included and flagged.

The SQL aggregation produced:

- 19,773 positive merchandise orders.
- 3,422 merchandise cancellation documents.
- 23,195 invoice documents in total.

All 23,195 rows matched the Python invoice table across
nine fields, including identifiers, timestamps, document types,
source-line counts, and integer-pence amounts.

## Rebuild reconciliation

- Merchandise source lines: 536,465.
- Signed merchandise amount: 979,270,888 pence (£9,792,708.88).
- Invoice documents with missing customer IDs: 1,410.

Missing customer identifiers remained NULL in SQL.
Cancellation documents remained separate from positive orders.

## Rebuild files

- SQL: sql/build_merchandise_invoices.sql
- Runner: scripts/03_rebuild_invoices_sql.py
- Result: sql_exports/merchandise_invoice_summary_sql.csv
- Evidence: sql_exports/merchandise_invoice_rebuild_checks.csv

The rebuilt invoice export and all nine field-comparison
records passed read-back verification.

## Independence of the checks

The earlier coverage check aggregated the existing Python
invoice export.

The invoice rebuild instead aggregated prepared line-level
Parquet records. Python still determines merchandise eligibility,
line amounts, and source-invoice timestamp bounds.

This verifies SQL invoice aggregation, not an independent
reimplementation of every raw-data preparation rule.

## Customer rebuild from SQL invoices

DuckDB rebuilt the customer table from
sql_exports/merchandise_invoice_summary_sql.csv.

All 4,362 customer rows matched the Python customer table across
11 fields. These include activity groups, purchase eligibility,
source-line counts, positive orders, cancellation-document counts,
and signed integer-pence amounts.

The customer table includes only valid customer identifiers.
Missing-ID invoices remain in a separate coverage export.

### Customer reconciliation

- Customer-linked merchandise lines: 404,879.
- Linked customers: 4,362.
- Purchasing customers: 4,334.
- Customer-linked positive orders: 18,402.
- Customer-linked cancellation documents: 3,383.
- Customer-linked net merchandise amount: 828,666,332 pence.
- Missing-ID net merchandise amount: 150,604,556 pence.
- Combined net merchandise amount: 979,270,888 pence.

Missing-ID coverage contains 1,371 positive orders and 39
cancellation documents. These 1,410 documents are not grouped
into an artificial customer.

Customer activity groups reconcile to 2,828 positive-only,
1,506 positive-and-cancellation, and 28 cancellation-only IDs.
Cancellation-only activity does not establish that the customer
never purchased outside the dataset period or reporting scope.

### Customer rebuild files

- SQL: sql/build_customers.sql
- Runner: scripts/04_rebuild_customers_sql.py
- Customers: sql_exports/customer_summary_sql.csv
- Evidence: sql_exports/customer_rebuild_checks.csv
- Missing-ID coverage: sql_exports/missing_id_invoice_coverage_sql.csv

All three exports passed read-back verification. All 11 customer
field comparisons passed. Exact repeated source rows remain included.

This check validates customer aggregation from SQL-built invoices.
It shares the Python-prepared merchandise scope, line amounts, and
source-invoice timestamp bounds used in the invoice rebuild.
