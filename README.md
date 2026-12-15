# retail-sales-data-pipeline
Reproducible retail transaction pipeline using Python, DuckDB SQL, Parquet, and Power BI.

## Running the pipeline

Download and extract this repository. Open PowerShell in the project
folder containing `requirements.txt`, `scripts`, and `sql`.

### 1. Supply the source workbook

Download the Online Retail dataset from the
[UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online+retail).

Create `data/raw` and place the extracted workbook at:

```text
data/raw/Online Retail.xlsx
```

Keep the workbook unchanged. The source workbook and generated Parquet
file are excluded from Git; the first script regenerates the Parquet file.

### 2. Set up Python

Run these commands once for a new project copy:

```powershell
# Create the local environment.
python -m venv .venv

# Install the recorded dependencies.
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These commands use the environment directly; activation is unnecessary.

### 3. Run the four scripts in order

Run each command separately. Continue only after the preceding script
finishes without an error.

```powershell
# Audit the workbook and build Python tables and Parquet.
.\.venv\Scripts\python.exe scripts\01_inspect_workbook.py

# Compare invoice coverage between Python and SQL.
.\.venv\Scripts\python.exe scripts\02_duckdb_invoice_summary.py

# Rebuild invoices from Parquet and compare every field.
.\.venv\Scripts\python.exe scripts\03_rebuild_invoices_sql.py

# Rebuild customers from SQL invoices and verify coverage.
.\.venv\Scripts\python.exe scripts\04_rebuild_customers_sql.py
```

The SQL queries are executed by the Python scripts. A separate DuckDB
application or cloud account is unnecessary.

### 4. Check the outputs

The pipeline regenerates:

- Python reporting tables in `results/`.
- Product-code treatment mapping in `metadata/`.
- Eligible merchandise lines in `data/processed/merchandise_lines.parquet`.
- SQL reporting tables and comparison evidence in `sql_exports/`.

Expected reconciliation results include:

- 536,465 eligible merchandise lines.
- 23,195 merchandise documents: 19,773 positive orders and
  3,422 cancellation documents.
- 4,362 identified customers.
- Exact Python-versus-SQL matches across nine invoice fields and
  eleven customer fields.

Amounts are stored as integer pence for exact reconciliation. Exact
repeated source rows remain included under the primary reporting rules.

### Missing customer IDs and cancellation documents

Missing customer IDs remain included in merchandise totals but are
excluded from the one-row-per-customer table. Their coverage is reported
separately, including in
`sql_exports/missing_id_invoice_coverage_sql.csv`.

Customer-linked net merchandise amount is 828,666,332 pence. The separate
missing-ID amount is 150,604,556 pence. Together they reconcile to
979,270,888 pence (£9,792,708.88).

Positive orders and cancellation documents remain separate throughout.
Cancellation documents are not counted as positive purchase orders.

See the [reporting rules](metadata/reporting-rules.md) and
[Python-versus-SQL validation](metadata/python-sql-validation.md)
for definitions, checks, and limitations.

## Fresh-download verification

A fresh-download run reproduced all eleven published reporting and SQL
CSVs exactly. Missing customer IDs and cancellation documents remained
separate. See the [validation record](metadata/fresh-download-validation.md).

To repeat the comparison, preserve the downloaded `results/*.csv` and
`sql_exports/*.csv` in `.verification/published/results/` and
`.verification/published/sql_exports/` before running the four scripts.

After completing the pipeline, run:

```powershell
# Compare regenerated CSVs with the preserved published copies.
.\.venv\Scripts\python.exe scripts\verify_fresh_download.py
```

The tested Python version, platform, and installed packages are recorded
in the [Python environment record](metadata/python-environment.txt).


## Power BI dashboard

### Merchandise overview

![Merchandise overview dashboard](figures/retail-merchandise-overview.png)

Merchandise amounts and document counts respond to the document-date
slicer. Positive orders and signed cancellation amounts are shown
separately. December 2011 includes records through December 9 only.

**Missing customer IDs - separate coverage:** The missing-ID cards show
subsets already included in merchandise totals. Their full-period net
merchandise amount is £1,506,045.56.

### Customer activity

![Customer activity dashboard](figures/retail-customer-activity.png)

Full-period identified-customer reporting shows 4,334 purchasing
customers, including 2,829 with at least two positive orders (65.27%).
Cancellation documents do not count as positive orders. These customer
summaries do not respond to the merchandise page's date slicer.

**Missing customer IDs - separate coverage:** Documents without customer
IDs are excluded from customer counts but remain included in merchandise
totals. The repeat-order percentage describes the recorded period and
is not a retention rate.

[Download the Power BI report](dashboard/retail-sales-dashboard.pbix)

### Open and refresh the Power BI report

1. Download and extract this repository.
2. Open `dashboard/retail-sales-dashboard.pbix` in Power BI Desktop.
3. Select **Home → Transform data → Data source settings**.
4. Select each CSV source, choose **Change Source**, and browse to the
   corresponding file in your extracted project:

   | Source | Local project file |
   |---|---|
   | Merchandise invoices | `results/merchandise_invoice_summary.csv` |
   | Customers | `results/customer_summary.csv` |

5. Confirm both changes and close Data source settings.
6. Select **Close & Apply** if Power Query is open, then
   **Home → Refresh**.
7. Reset the merchandise date slicer and clear chart selections before
   checking the full-period results.

The supplied reporting CSVs are sufficient to refresh the dashboard.
To rebuild them from the original workbook, follow the pipeline
instructions above.

#### Refresh checks

| Check | Expected full-period value |
|---|---:|
| Net merchandise amount | £9,792,708.88 |
| Positive merchandise orders | 19,773 |
| Cancellation documents | 3,422 |
| Purchasing customers | 4,334 |
| Repeat-order customers | 2,829 |
| Repeat-order percentage | 65.27% |

Positive orders and cancellation documents must remain separate.
Cancellation documents do not increase purchase frequency.

#### Missing customer IDs - separate coverage

| Check | Expected full-period value |
|---|---:|
| Missing-ID net merchandise amount | £1,506,045.56 |
| Missing-ID positive orders | 1,371 |
| Missing-ID cancellation documents | 39 |

These are subsets already included in merchandise totals. Missing
customer IDs remain null and are excluded from identified-customer
counts. Do not remove their invoice rows or replace missing IDs with zero.

#### Date-filter check

On Merchandise overview, select January 1–31, 2011:

- Net merchandise: £580,406.89.
- Positive merchandise orders: 1,081.
- Cancellation documents: 247.

Separate missing-ID coverage should show £107,634.07 net merchandise,
98 positive orders, and 5 cancellation documents.

Navigate to Customer activity. Purchasing customers should remain
4,334 and repeat-order customers 2,829 because this page summarizes
the full recorded period.

Reset the date slicer after testing and save the report.
