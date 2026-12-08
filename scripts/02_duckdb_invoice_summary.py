from pathlib import Path

import duckdb
import pandas as pd

# Locate the verified exports and SQL file.
project_dir = Path(__file__).resolve().parents[1]

invoice_file = (
    project_dir / "results" / "merchandise_invoice_summary.csv"
)
coverage_file = (
    project_dir
    / "results"
    / "merchandise_invoice_customer_coverage.csv"
)
sql_file = project_dir / "sql" / "invoice_coverage.sql"

for path in [invoice_file, coverage_file, sql_file]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing file: {path}")

# Build an independent Python summary.
invoices = pd.read_csv(
    invoice_file,
    dtype={"invoice_id": "string", "customer_id": "string"},
)

assert invoices["invoice_id"].notna().all()
assert invoices["invoice_id"].is_unique

invoices["customer_id_status"] = "Valid"
invoices.loc[
    invoices["customer_id"].isna(),
    "customer_id_status",
] = "Missing"

group_columns = ["document_type", "customer_id_status"]

python_summary = (
    invoices.groupby(group_columns, as_index=False)
    .agg(
        documents=("invoice_id", "size"),
        source_lines=("source_lines", "sum"),
        signed_amount_pence=("signed_amount_pence", "sum"),
    )
    .sort_values(group_columns)
    .reset_index(drop=True)
)

# Create a temporary database with explicit column types.
with duckdb.connect(":memory:") as connection:
    connection.execute("""
        CREATE TABLE merchandise_invoices (
            invoice_id VARCHAR,
            customer_id VARCHAR,
            document_type VARCHAR,
            source_lines BIGINT,
            signed_amount_pence BIGINT
        )
    """)

    # Read identifiers as text and amounts as exact integers.
    connection.execute("""
        INSERT INTO merchandise_invoices
        SELECT
            invoice_id,
            customer_id,
            document_type,
            CAST(source_lines AS BIGINT),
            CAST(signed_amount_pence AS BIGINT)
        FROM read_csv(
            ?,
            header = true,
            all_varchar = true,
            nullstr = ''
        )
    """, [str(invoice_file)])

    # Run the SQL stored in its own file.
    result = connection.execute(
        sql_file.read_text(encoding="utf-8")
    )

    column_names = [column[0] for column in result.description]

    # Fetch integer totals without converting them to floats.
    sql_summary = pd.DataFrame(
        result.fetchall(),
        columns=column_names,
    )

# Compare every SQL value with the Python calculation.
pd.testing.assert_frame_equal(
    sql_summary,
    python_summary,
    check_dtype=False,
    check_exact=True,
)

# Compare document counts and amounts with the published export.
published_coverage = (
    pd.read_csv(coverage_file)
    .sort_values(group_columns)
    .reset_index(drop=True)
)

pd.testing.assert_frame_equal(
    sql_summary[published_coverage.columns],
    published_coverage,
    check_dtype=False,
    check_exact=True,
)

# Reconcile all four reporting buckets.
assert len(sql_summary) == 4
assert sql_summary["documents"].sum() == 23195
assert sql_summary["source_lines"].sum() == 536465
assert sql_summary["signed_amount_pence"].sum() == 979270888

print("\nDuckDB invoice coverage summary")
print(sql_summary.to_string(index=False))

print("\nSQL matches Python exactly, including integer-pence totals.")
print("SQL also matches the saved invoice-coverage export.")
print("Missing IDs and cancellation documents remain separate.")

# Create a separate folder for SQL outputs.
sql_exports_dir = project_dir / "sql_exports"
sql_exports_dir.mkdir(exist_ok=True)

summary_file = sql_exports_dir / "invoice_coverage_sql.csv"
checks_file = sql_exports_dir / "invoice_coverage_checks.csv"

# Record the comparisons that completed successfully above.
comparison_checks = pd.DataFrame({
    "check": [
        "sql_matches_python_exactly",
        "sql_matches_saved_invoice_coverage",
        "four_reporting_buckets",
        "document_total",
        "source_line_total",
        "integer_pence_total",
    ],
    "passed": [
        True,
        True,
        len(sql_summary) == 4,
        sql_summary["documents"].sum() == 23195,
        sql_summary["source_lines"].sum() == 536465,
        sql_summary["signed_amount_pence"].sum() == 979270888,
    ],
})

assert comparison_checks["passed"].all()

# Export SQL results without changing Python exports.
sql_summary.to_csv(summary_file, index=False)
comparison_checks.to_csv(checks_file, index=False)

# Verify both files after saving.
pd.testing.assert_frame_equal(
    pd.read_csv(summary_file),
    sql_summary,
    check_dtype=False,
    check_exact=True,
)

pd.testing.assert_frame_equal(
    pd.read_csv(checks_file),
    comparison_checks,
    check_dtype=False,
    check_exact=True,
)

print("\nSQL summary exported: 4 rows.")
print("Comparison evidence exported: 6 passing checks.")
print("SQL exports verified.")