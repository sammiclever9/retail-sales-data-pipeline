# Merchandise reporting rules

## Reporting scope

The merchandise view includes candidate merchandise lines
with a nonmissing description and either:

- Positive quantity and positive unit price without a cancellation prefix.
- Negative quantity and positive unit price with a C cancellation prefix.

Delivery charges, discounts, fees, commissions, vouchers,
manual entries, samples, bad-debt adjustments, unresolved
special codes, and zero-price lines remain separate.

Product treatment is an analytical proposal based on observed
codes and descriptions, not a verified accounting classification.

## Amount calculation

Each line amount is Quantity multiplied by UnitPrice.
Amounts are rounded to the nearest penny using ROUND_HALF_UP
and stored as integer pence.

Cancellation-marked amounts retain their negative sign.

Recorded net merchandise amount is the signed sum within this
scope. It is not total company revenue or profit, and cancellation
markers do not establish confirmed physical product returns.

## Exact-repeat policy

The primary view retains every source row.

Extra exact repeats are flagged across the original eight columns.
The first occurrence is retained in the deduplicated sensitivity
scenario; subsequent identical occurrences are excluded there only.

There is no explicit source invoice-line identifier.
Identical rows cannot conclusively be classified as extraction errors.

## Duplicate sensitivity

- Primary recorded net merchandise amount: £9,792,708.88.
- Deduplicated sensitivity amount: £9,771,318.16.
- Signed difference: £21,390.72, approximately 0.22% of the primary total.
- Extra exact-repeat merchandise lines: 5,257.

The source workbook remains unchanged.

## Customer eligibility

A valid CustomerID is a positive whole-number identifier,
normalized to text. Missing IDs remain missing.

Customer-linked reporting includes merchandise lines with
valid customer IDs.

Purchasing customers must have at least one eligible positive-value
merchandise line within the observed dataset.

Customers appearing only on cancellation-marked merchandise lines
remain in a separate cancellation-only group. This does not establish
that they never purchased outside the observation period or scope.

Missing customer IDs are not replaced with zero or combined into
one artificial customer.

## Customer coverage

The merchandise view contains:

| ID status | Source lines | Signed merchandise amount, GBP |
|---|---:|---:|
| Valid | 404,879 | 8,286,663.32 |
| Missing | 131,586 | 1,506,045.56 |
| Invalid | 0 | 0.00 |

All three groups remain in the primary merchandise totals.

There are 4,362 linked customer IDs:

- 2,828 with positive activity only.
- 1,506 with positive and cancellation-marked activity.
- 28 with cancellation-marked activity only.

The purchasing-customer count is 4,334.

Cancellation-only customers account for 99 source lines and
-£3,922.98 in signed merchandise amounts.

Exact repeated rows remain included under the primary reporting policy.