from pathlib import Path

import duckdb
import pandas as pd

# Locate SQL invoices and Python reference tables.
project_dir = Path(__file__).resolve().parents[1]

invoice_file = (
    project_dir / "sql_exports" / "merchandise_invoice_summary_sql.csv"
)
customer_file = project_dir / "results" / "customer_summary.csv"
coverage_file = (
    project_dir / "results"
    / "merchandise_invoice_customer_coverage.csv"
)
sql_file = project_dir / "sql" / "build_customers.sql"

for path in [invoice_file, customer_file, coverage_file, sql_file]:
    if not path.is_file():
        raise FileNotFoundError(f"Missing file: {path}")

# Reject an empty saved query.
customer_sql = sql_file.read_text(encoding="utf-8").strip()
if not customer_sql:
    raise ValueError(f"SQL file is empty: {sql_file}")

with duckdb.connect(":memory:") as connection:
    # Preserve identifiers as text and missing customers as NULL.
    connection.read_csv(
        str(invoice_file),
        all_varchar=True,
    ).create_view("invoice_source")

    # Verify that empty customer fields were read as NULL.
    missing_invoice_count = connection.execute("""
        SELECT COUNT(*)
        FROM invoice_source
        WHERE customer_id IS NULL
    """).fetchone()[0]

    assert missing_invoice_count == 1410, (
        "Missing customer IDs were not preserved as expected."
    )

    # Check invoice uniqueness and recognized document types.
    invalid_documents = connection.execute("""
        SELECT invoice_id
        FROM invoice_source
        WHERE invoice_id IS NULL
            OR document_type IS NULL
            OR document_type NOT IN (
                'Positive merchandise order',
                'Merchandise cancellation document'
            )
    """).fetchall()

    duplicate_invoices = connection.execute("""
        SELECT invoice_id
        FROM invoice_source
        GROUP BY invoice_id
        HAVING COUNT(*) > 1
    """).fetchall()

    assert not invalid_documents
    assert not duplicate_invoices

    # Rebuild the customer table using SQL.
    result = connection.execute(customer_sql)
    columns = [column[0] for column in result.description]

    sql_customers = pd.DataFrame(
        result.fetchall(),
        columns=columns,
    )

    # Check missing-ID coverage independently of customer aggregation.
    result = connection.execute("""
        SELECT
            document_type,
            CASE
                WHEN customer_id IS NULL THEN 'Missing'
                ELSE 'Valid'
            END AS customer_id_status,
            COUNT(*) AS documents,
            CAST(
                SUM(CAST(signed_amount_pence AS BIGINT))
                AS BIGINT
            ) AS signed_amount_pence
        FROM invoice_source
        GROUP BY document_type, customer_id_status
        ORDER BY document_type, customer_id_status
    """)

    coverage_columns = [
        column[0] for column in result.description
    ]
    sql_coverage = pd.DataFrame(
        result.fetchall(),
        columns=coverage_columns,
    )

# Load the Python customer reference.
python_customers = pd.read_csv(
    customer_file,
    dtype={"customer_id": "string"},
)

# Normalize text storage without inventing identifiers.
for table in [sql_customers, python_customers]:
    table["customer_id"] = table["customer_id"].astype("string")
    table["activity_group"] = table["activity_group"].astype("string")

    assert table["customer_id"].notna().all()
    assert table["customer_id"].is_unique
    assert len(table) == 4362

sql_customers = sql_customers.sort_values(
    "customer_id"
).reset_index(drop=True)

python_customers = python_customers.sort_values(
    "customer_id"
).reset_index(drop=True)

# Compare all customer fields and exact amounts.
pd.testing.assert_frame_equal(
    sql_customers,
    python_customers,
    check_dtype=False,
    check_exact=True,
)

# Compare missing-ID and linked-invoice coverage separately.
python_coverage = (
    pd.read_csv(coverage_file)
    .sort_values(["document_type", "customer_id_status"])
    .reset_index(drop=True)
)

pd.testing.assert_frame_equal(
    sql_coverage,
    python_coverage,
    check_dtype=False,
    check_exact=True,
)

# Reconcile customer counts, orders, and signed amounts.
assert sql_customers["is_purchasing_customer"].sum() == 4334
assert sql_customers["positive_orders"].sum() == 18402
assert sql_customers["cancellation_documents"].sum() == 3383
assert sql_customers["source_lines"].sum() == 404879

linked_pence = int(
    sql_customers["net_merchandise_pence"].sum()
)
missing_coverage = sql_coverage.loc[
    sql_coverage["customer_id_status"].eq("Missing")
]
missing_pence = int(
    missing_coverage["signed_amount_pence"].sum()
)

assert linked_pence == 828666332
assert missing_pence == 150604556
assert linked_pence + missing_pence == 979270888
assert missing_coverage["documents"].sum() == 1410

print("\nSQL customer activity groups")
print(sql_customers["activity_group"].value_counts())

print("\nAll 4,362 SQL customers match Python across 11 fields.")
print("Customer-linked amount: 828,666,332 pence.")
print("Missing-ID amount: 150,604,556 pence.")
print("Missing-ID coverage matches Python separately.")
print("Positive orders and cancellation documents remain separate.")

# Record exact comparisons for all customer fields.
field_checks = []

for column in python_customers.columns:
    pd.testing.assert_series_equal(
        sql_customers[column],
        python_customers[column],
        check_dtype=False,
        check_exact=True,
    )

    field_checks.append({
        "column": column,
        "compared_customers": len(sql_customers),
        "matches": True,
    })

customer_checks = pd.DataFrame(field_checks)

# Keep missing-ID documents outside the customer table.
missing_coverage_export = missing_coverage.reset_index(drop=True)

# Define separate SQL output files.
sql_exports_dir = project_dir / "sql_exports"
sql_exports_dir.mkdir(exist_ok=True)

customer_output = sql_exports_dir / "customer_summary_sql.csv"
checks_output = sql_exports_dir / "customer_rebuild_checks.csv"
missing_output = (
    sql_exports_dir / "missing_id_invoice_coverage_sql.csv"
)

# Save customer results, evidence, and missing-ID coverage.
sql_customers.to_csv(customer_output, index=False)
customer_checks.to_csv(checks_output, index=False)
missing_coverage_export.to_csv(missing_output, index=False)

# Read customer identifiers as text.
saved_customers = pd.read_csv(
    customer_output,
    dtype={
        "customer_id": "string",
        "activity_group": "string",
    },
)

saved_checks = pd.read_csv(checks_output)
saved_missing = pd.read_csv(missing_output)

# Verify every exported value.
for saved, expected in [
    (saved_customers, sql_customers),
    (saved_checks, customer_checks),
    (saved_missing, missing_coverage_export),
]:
    pd.testing.assert_frame_equal(
        saved.reset_index(drop=True),
        expected.reset_index(drop=True),
        check_dtype=False,
        check_exact=True,
    )

# Verify customer identity and separate missing-ID totals.
assert saved_customers["customer_id"].notna().all()
assert saved_customers["customer_id"].is_unique
assert len(saved_customers) == 4362
assert len(saved_checks) == 11
assert saved_checks["matches"].all()

assert len(saved_missing) == 2
assert saved_missing["customer_id_status"].eq("Missing").all()
assert saved_missing["documents"].sum() == 1410
assert saved_missing["signed_amount_pence"].sum() == 150604556

print("\nSQL customer export verified: 4,362 rows.")
print("Customer field-comparison checks verified: 11.")
print("Missing-ID coverage export verified: 2 document-type rows.")
print("All amounts remain in exact integer pence.")
