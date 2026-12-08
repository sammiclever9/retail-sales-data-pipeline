# Fresh-download validation

A fresh GitHub ZIP download was tested using Python 3.13.14 and a newly
created virtual environment with the repository's recorded dependencies.

Before running the pipeline, the four published Python reporting CSVs
and seven SQL CSVs were preserved in `.verification/published/`.

The unchanged Online Retail workbook was placed in `data/raw/`.
All four pipeline scripts then completed successfully in order.

## Results

- The regenerated Parquet file contained 536,465 eligible merchandise
  lines, including 131,586 lines with missing customer IDs.
- All 23,195 SQL invoices matched Python across nine fields.
- All 4,362 SQL customers matched Python across eleven fields.
- The comparison script confirmed that all eleven regenerated CSVs
  matched their preserved published copies, including row order,
  column order, and saved field values.

The merchandise documents comprised 19,773 positive orders and
3,422 cancellation documents. These remained separate.

## Missing customer IDs

Missing customer IDs remained included in merchandise totals and
excluded from the identified-customer table.

Customer-linked net merchandise amounted to 828,666,332 pence.
The separate missing-ID amount was 150,604,556 pence.
Together they reconciled to 979,270,888 pence.

Missing-ID invoice coverage retained separate rows for positive orders
and cancellation documents.

## Scope

This check demonstrates reproducibility against the preserved exports.
It does not independently establish the correctness of the source data
or reporting definitions.

The regenerated Parquet file passed the pipeline's checks; it was not
compared with a preserved published Parquet file.