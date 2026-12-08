from pathlib import Path

import duckdb
import pandas as pd

# Locate the line dataset and Python invoice reference.
project_dir = Path(__file__).resolve().parents[1]
parquet_file = (
    project_dir / "data" / "processed" / "merchandise_lines.parquet"
)
reference_file = (
    project_dir / "results" / "merchandise_invoice_summary.csv"
)
sql_file = project_dir / "sql" / "build_merchandise_invoices.sql"

for path in [parquet_file, reference_file, sql_file]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing file: {path}")

# Stop if the saved SQL file is empty.
invoice_sql = sql_file.read_text(encoding="utf-8").strip()

if not invoice_sql:
    raise ValueError(f"SQL file is empty: {sql_file}")

with duckdb.connect(":memory:") as connection:
    # Expose the typed Parquet data to SQL.
    connection.read_parquet(str(parquet_file)).create_view(
        "merchandise_lines"
    )

    # Check attributes before aggregating invoices.
    inconsistent_invoices = connection.execute("""
        SELECT invoice_id
        FROM merchandise_lines
        GROUP BY invoice_id
        HAVING
            COUNT(DISTINCT transaction_category) <> 1
            OR COUNT(DISTINCT customer_id) > 1
            OR (
                COUNT(customer_id) > 0
                AND COUNT(customer_id) < COUNT(*)
            )
            OR COUNT(DISTINCT country) <> 1
            OR COUNT(country) <> COUNT(*)
            OR COUNT(DISTINCT source_invoice_first_timestamp) <> 1
            OR COUNT(source_invoice_first_timestamp) <> COUNT(*)
            OR COUNT(DISTINCT source_invoice_last_timestamp) <> 1
            OR COUNT(source_invoice_last_timestamp) <> COUNT(*)
    """).fetchall()

    assert not inconsistent_invoices, (
        f"Inconsistent invoice attributes: {inconsistent_invoices[:5]}"
    )

        # Execute the saved invoice query.
    result = connection.execute(invoice_sql)

    columns = [column[0] for column in result.description]
    sql_invoices = pd.DataFrame(
        result.fetchall(),
        columns=columns,
    )

# Load the existing Python invoice table.
python_invoices = pd.read_csv(
    reference_file,
    dtype={"invoice_id": "string", "customer_id": "string"},
    parse_dates=["first_timestamp", "last_timestamp"],
)

# Normalize textual storage without filling missing IDs.
text_columns = [
    "invoice_id",
    "transaction_category",
    "customer_id",
    "country",
    "document_type",
]

for table in [sql_invoices, python_invoices]:
    for column in text_columns:
        table[column] = table[column].astype("string")

# Check invoice identities before comparing values.
for table in [sql_invoices, python_invoices]:
    assert table["invoice_id"].notna().all()
    assert table["invoice_id"].is_unique
    assert len(table) == 23195

sql_invoices = sql_invoices.sort_values(
    "invoice_id"
).reset_index(drop=True)

python_invoices = python_invoices.sort_values(
    "invoice_id"
).reset_index(drop=True)

# Compare every invoice field, including dates and exact pence.
pd.testing.assert_frame_equal(
    sql_invoices,
    python_invoices,
    check_dtype=False,
    check_exact=True,
)

# Reconcile line counts, amounts, and missing-ID documents.
assert sql_invoices["source_lines"].sum() == 536465
assert sql_invoices["signed_amount_pence"].sum() == 979270888
assert sql_invoices["customer_id"].isna().sum() == 1410

# Keep cancellation documents separate from positive orders.
document_counts = sql_invoices["document_type"].value_counts()

assert document_counts["Positive merchandise order"] == 19773
assert document_counts["Merchandise cancellation document"] == 3422

print("\nSQL-built invoice document counts")
print(document_counts)

print("\nAll 23,195 SQL invoices match Python exactly.")
print("Source lines and integer-pence totals reconcile.")
print("Missing customer IDs remain NULL and separate.")

# Record an exact comparison for every invoice field.
field_checks = []

for column in python_invoices.columns:
    pd.testing.assert_series_equal(
        sql_invoices[column],
        python_invoices[column],
        check_dtype=False,
        check_exact=True,
    )

    field_checks.append({
        "column": column,
        "compared_invoices": len(sql_invoices),
        "matches": True,
    })

comparison_evidence = pd.DataFrame(field_checks)

# Keep SQL outputs separate from Python reference files.
sql_exports_dir = project_dir / "sql_exports"
sql_exports_dir.mkdir(exist_ok=True)

invoice_output = (
    sql_exports_dir / "merchandise_invoice_summary_sql.csv"
)
checks_output = (
    sql_exports_dir / "merchandise_invoice_rebuild_checks.csv"
)

sql_invoices.to_csv(invoice_output, index=False)
comparison_evidence.to_csv(checks_output, index=False)

# Read identifiers as text and preserve missing customer IDs.
saved_invoices = pd.read_csv(
    invoice_output,
    dtype={column: "string" for column in text_columns},
    parse_dates=["first_timestamp", "last_timestamp"],
)

saved_checks = pd.read_csv(checks_output)

# Verify the exported invoice records and comparison evidence.
pd.testing.assert_frame_equal(
    saved_invoices,
    sql_invoices,
    check_dtype=False,
    check_exact=True,
)

pd.testing.assert_frame_equal(
    saved_checks,
    comparison_evidence,
    check_dtype=False,
    check_exact=True,
)

assert saved_invoices["customer_id"].isna().sum() == 1410
assert saved_checks["matches"].all()

print("\nSQL invoice export verified: 23,195 rows.")
print(f"Field-comparison checks verified: {len(saved_checks)}.")
print("Missing IDs and cancellation documents remain separate.")