from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd

# Locate the project and source workbook.
project_dir = Path(__file__).resolve().parents[1]
input_file = project_dir / "data" / "raw" / "Online Retail.xlsx"

# Stop if the workbook is missing.
if not input_file.is_file():
    raise FileNotFoundError(f"Missing input file: {input_file}")

# Open the workbook for reading.
with pd.ExcelFile(input_file, engine="openpyxl") as workbook:
    # Display the available worksheet names.
    print("\nWorkbook sheets")
    print(workbook.sheet_names)

    # Inspect each sheet without editing the workbook.
    for sheet_name in workbook.sheet_names:
        retail = pd.read_excel(
            workbook,
            sheet_name=sheet_name,
        )

        # Report the imported table dimensions.
        print(f"\nSheet: {sheet_name}")
        print(f"Rows: {retail.shape[0]:,}")
        print(f"Columns: {retail.shape[1]}")

        # Display the original column names.
        print("\nColumn names")
        print(retail.columns.tolist())

        # Preview the first five invoice lines.
        print("\nFirst five records")
        print(retail.head().to_string(index=False))

        # Show the data types inferred during import.
        print("\nImported data types")
        print(retail.dtypes)



        # Count missing cells in each column.
        missing_counts = retail.isna().sum()

        print("\nMissing values by column")
        print(missing_counts)

        # Count empty or whitespace-only text separately.
        blank_counts = retail.apply(
            lambda column: column.map(
                lambda value: (
                    isinstance(value, str)
                    and value.strip() == ""
                )
            ).sum()
        )

        print("\nBlank text values by column")
        print(blank_counts)

        # Identify rows identical across all eight columns.
        extra_duplicates = retail.duplicated(keep="first")
        all_duplicate_rows = retail.duplicated(keep=False)

        print("\nExact duplicate-row audit")
        print(pd.Series({
            "extra_duplicate_rows": int(extra_duplicates.sum()),
            "rows_in_duplicate_groups": int(all_duplicate_rows.sum()),
        }))

        # Preview repeated rows without deleting them.
        print("\nFirst ten rows in duplicate groups")
        print(
            retail.loc[all_duplicate_rows]
            .head(10)
            .to_string(index=False)
        )
        print("\nWorkbook inspection completed. Source file unchanged.")
        # Create working identifiers without changing source values.
        invoice_text = retail["InvoiceNo"].astype("string").str.strip()
        cancellation_flag = invoice_text.str.upper().str.startswith("C")

        # Check quantities and prices for finite numeric values.
        quantity = pd.to_numeric(retail["Quantity"], errors="coerce")
        price = pd.to_numeric(retail["UnitPrice"], errors="coerce")

        quantity_finite = (
            quantity.notna()
            & ~quantity.isin([float("inf"), float("-inf")])
        )
        price_finite = (
            price.notna()
            & ~price.isin([float("inf"), float("-inf")])
        )

        print("\nQuantity audit")
        print(pd.Series({
            "missing_or_nonfinite": int((~quantity_finite).sum()),
            "negative": int((quantity_finite & quantity.lt(0)).sum()),
            "zero": int((quantity_finite & quantity.eq(0)).sum()),
            "positive": int((quantity_finite & quantity.gt(0)).sum()),
            "fractional": int(
                (quantity_finite & quantity.mod(1).ne(0)).sum()
            ),
        }))

        print("\nUnit-price audit")
        print(pd.Series({
            "missing_or_nonfinite": int((~price_finite).sum()),
            "negative": int((price_finite & price.lt(0)).sum()),
            "zero": int((price_finite & price.eq(0)).sum()),
            "positive": int((price_finite & price.gt(0)).sum()),
        }))

        # Compare cancellation indicators with quantity signs.
        quantity_sign = pd.Series(
            "Invalid",
            index=retail.index,
            dtype="string",
        )
        quantity_sign.loc[quantity_finite & quantity.lt(0)] = "Negative"
        quantity_sign.loc[quantity_finite & quantity.eq(0)] = "Zero"
        quantity_sign.loc[quantity_finite & quantity.gt(0)] = "Positive"

        print("\nCancellation indicator versus quantity")
        print(pd.crosstab(
            cancellation_flag,
            quantity_sign,
            rownames=["invoice_starts_with_C"],
            colnames=["quantity_sign"],
            dropna=False,
        ))

        # Preview unusual combinations and nonpositive prices.
        needs_review = (
            ~quantity_finite
            | ~price_finite
            | price.le(0)
            | quantity.eq(0)
            | (cancellation_flag & quantity.gt(0))
            | (~cancellation_flag & quantity.lt(0))
        )

        print("\nFirst twenty records needing review")
        print(
            retail.loc[
                needs_review,
                [
                    "InvoiceNo", "StockCode", "Description",
                    "Quantity", "UnitPrice", "CustomerID",
                ],
            ].head(20).to_string(index=False)
        )
                # Classify price signs for inspection.
        price_sign = pd.Series(
            "Invalid",
            index=retail.index,
            dtype="string",
        )
        price_sign.loc[price_finite & price.lt(0)] = "Negative"
        price_sign.loc[price_finite & price.eq(0)] = "Zero"
        price_sign.loc[price_finite & price.gt(0)] = "Positive"

        # Cross-check cancellation, quantity, and price signs.
        sign_summary = pd.crosstab(
            [cancellation_flag, quantity_sign],
            price_sign,
            rownames=["invoice_starts_with_C", "quantity_sign"],
            colnames=["price_sign"],
            dropna=False,
        )

        print("\nTransaction-sign combinations")
        print(sign_summary)

        # Confirm every source line was counted.
        assert int(sign_summary.to_numpy().sum()) == len(retail)

        # Inspect both negative-price records.
        review_columns = [
            "InvoiceNo", "StockCode", "Description",
            "Quantity", "UnitPrice", "CustomerID", "Country",
        ]

        print("\nNegative-price records")
        print(
            retail.loc[
                price_finite & price.lt(0),
                review_columns,
            ].to_string(index=False)
        )

        # Inspect negative quantities without a cancellation prefix.
        unmarked_negative = (
            ~cancellation_flag
            & quantity_finite
            & quantity.lt(0)
        )

        print("\nUnmarked negative-quantity examples")
        print(
            retail.loc[unmarked_negative, review_columns]
            .head(20)
            .to_string(index=False)
        )
                # Classify price signs for inspection.
        price_sign = pd.Series(
            "Invalid",
            index=retail.index,
            dtype="string",
        )
        price_sign.loc[price_finite & price.lt(0)] = "Negative"
        price_sign.loc[price_finite & price.eq(0)] = "Zero"
        price_sign.loc[price_finite & price.gt(0)] = "Positive"

        # Cross-check cancellation, quantity, and price signs.
        sign_summary = pd.crosstab(
            [cancellation_flag, quantity_sign],
            price_sign,
            rownames=["invoice_starts_with_C", "quantity_sign"],
            colnames=["price_sign"],
            dropna=False,
        )

        print("\nTransaction-sign combinations")
        print(sign_summary)

        # Confirm every source line was counted.
        assert int(sign_summary.to_numpy().sum()) == len(retail)

        # Inspect both negative-price records.
        review_columns = [
            "InvoiceNo", "StockCode", "Description",
            "Quantity", "UnitPrice", "CustomerID", "Country",
        ]

        print("\nNegative-price records")
        print(
            retail.loc[
                price_finite & price.lt(0),
                review_columns,
            ].to_string(index=False)
        )

        # Inspect negative quantities without a cancellation prefix.
        unmarked_negative = (
            ~cancellation_flag
            & quantity_finite
            & quantity.lt(0)
        )

        print("\nUnmarked negative-quantity examples")
        print(
            retail.loc[unmarked_negative, review_columns]
            .head(20)
            .to_string(index=False)
        )
                # Create a separate working table.
        classified = retail.copy()

        # Define mutually exclusive observed patterns.
        category_masks = {
            "Positive-value line": (
                ~cancellation_flag
                & quantity_finite
                & price_finite
                & quantity.gt(0)
                & price.gt(0)
            ),
            "Cancellation-marked line": (
                cancellation_flag
                & quantity_finite
                & price_finite
                & quantity.lt(0)
                & price.gt(0)
            ),
            "Zero-price negative quantity": (
                ~cancellation_flag
                & quantity_finite
                & price_finite
                & quantity.lt(0)
                & price.eq(0)
            ),
            "Zero-price positive quantity": (
                ~cancellation_flag
                & quantity_finite
                & price_finite
                & quantity.gt(0)
                & price.eq(0)
            ),
            "Negative-price line": (
                quantity_finite
                & price_finite
                & price.lt(0)
            ),
        }

        # Detect overlapping rules before assigning labels.
        rule_matches = pd.DataFrame(category_masks).sum(axis=1)
        assert rule_matches.le(1).all(), "Category rules overlap."

        # Preserve unexpected combinations for review.
        classified["transaction_category"] = "Needs review"

        for category, mask in category_masks.items():
            classified.loc[mask, "transaction_category"] = category

        # Count categories without deleting source rows.
        category_counts = (
            classified["transaction_category"]
            .value_counts()
            .reindex(
                list(category_masks) + ["Needs review"],
                fill_value=0,
            )
        )

        print("\nTransaction-category counts")
        print(category_counts)

        # Reconcile the classified table to the source.
        assert len(classified) == len(retail)
        assert category_counts.sum() == len(retail)

        print("\nCategory counts reconcile. All source rows retained.")
                # Create working product fields without editing the source.
        stock_text = (
            classified["StockCode"]
            .astype("string")
            .str.strip()
            .str.upper()
        )
        description_text = (
            classified["Description"]
            .astype("string")
            .str.strip()
        )

        # Flag unusual code formats for inspection only.
        ordinary_code_pattern = stock_text.str.fullmatch(
            r"\d{5}[A-Z]*",
            na=False,
        )
        unusual_code = ~ordinary_code_pattern

        print("\nProduct-code format audit")
        print(pd.Series({
            "matches_working_pattern": int(ordinary_code_pattern.sum()),
            "other_formats": int(unusual_code.sum()),
            "distinct_other_codes": int(
                stock_text.loc[unusual_code].nunique()
            ),
        }))

        # Summarize unusual codes and their descriptions.
        code_review = pd.DataFrame({
            "stock_code": stock_text,
            "description": description_text,
            "transaction_category": classified["transaction_category"],
        })

        unusual_code_summary = (
            code_review.loc[unusual_code]
            .groupby(
                ["stock_code", "description"],
                dropna=False,
            )
            .size()
            .rename("line_count")
            .reset_index()
            .sort_values(
                ["line_count", "stock_code"],
                ascending=[False, True],
            )
        )

        print("\nUnusual product codes and descriptions")
        print(
            unusual_code_summary.head(40).to_string(index=False)
        )

        # Show how unusual codes span transaction categories.
        print("\nUnusual codes by transaction category")
        print(pd.crosstab(
            code_review.loc[unusual_code, "stock_code"],
            code_review.loc[unusual_code, "transaction_category"],
        ).to_string())

        # Reconcile the review summary with flagged lines.
        assert unusual_code_summary["line_count"].sum() == (
            unusual_code.sum()
        )

        print("\nProduct-code review counts reconcile.")
                # Define explicit treatment for reviewed special codes.
        treatment_groups = {
            "Delivery charge": ["POST", "DOT", "C2"],
            "Discount": ["D"],
            "Fee or commission": [
                "BANK CHARGES", "AMAZONFEE", "CRUK",
            ],
            "Bad-debt adjustment": ["B"],
            "Manual entry - unresolved": ["M"],
            "Samples - separate": ["S"],
            "Gift voucher - separate": [
                "GIFT_0001_10",
                "GIFT_0001_20",
                "GIFT_0001_30",
                "GIFT_0001_40",
                "GIFT_0001_50",
            ],
            "Special-code merchandise candidate": [
                "DCGS0003", "DCGS0004", "DCGS0069",
                "DCGS0070", "DCGS0076",
                "DCGSSBOY", "DCGSSGIRL", "PADS",
            ],
            "Special code - unresolved": [
                "DCGS0055", "DCGS0057", "DCGS0066P",
                "DCGS0067", "DCGS0068", "DCGS0071",
                "DCGS0072", "DCGS0073", "DCGS0074",
            ],
        }

        # Build and check the explicit mapping.
        mapping_rows = [
            {"stock_code": code, "product_treatment": treatment}
            for treatment, codes in treatment_groups.items()
            for code in codes
        ]

        product_mapping = pd.DataFrame(mapping_rows)
        assert product_mapping["stock_code"].is_unique
        assert len(product_mapping) == 32

        treatment_lookup = product_mapping.set_index(
            "stock_code"
        )["product_treatment"]

        # Retain ordinary codes as candidates, not confirmed sales.
        classified["product_treatment"] = stock_text.map(
            treatment_lookup
        ).fillna("Standard-code merchandise candidate")

        # Stop if an unusual code lacks an explicit mapping.
        unmapped_special = (
            unusual_code
            & ~stock_text.isin(treatment_lookup.index)
        )
        assert not unmapped_special.any(), "Unmapped special codes."

        # Cross-check product treatment against transaction signs.
        treatment_summary = pd.crosstab(
            classified["product_treatment"],
            classified["transaction_category"],
        )

        print("\nProduct treatment by transaction category")
        print(treatment_summary.to_string())

        assert treatment_summary.to_numpy().sum() == len(retail)

        print("\nWorking product-code mapping prepared. No rows removed.")

                # Identify both merchandise-candidate groups.
        merchandise_candidate = classified["product_treatment"].isin([
            "Standard-code merchandise candidate",
            "Special-code merchandise candidate",
        ])

        # Flag missing or blank descriptions.
        description_missing = (
            description_text.isna()
            | description_text.fillna("").eq("")
        )

        # Summarize description completeness by transaction category.
        description_review = pd.DataFrame({
            "transaction_category": classified["transaction_category"],
            "description_missing": description_missing,
        })

        description_audit = (
            description_review.loc[merchandise_candidate]
            .groupby("transaction_category")
            .agg(
                candidate_lines=("description_missing", "size"),
                missing_descriptions=("description_missing", "sum"),
            )
        )

        print("\nMerchandise-candidate description audit")
        print(description_audit.to_string())

        # Screen descriptions for possible adjustment language.
        review_pattern = (
            r"\b(?:adjust|adjustment|damaged|damage|faulty|"
            r"missing|lost|found|check|checked|counted|"
            r"stocktake|smashed|unsaleable|destroyed|"
            r"ebay|amazon)\b"
        )

        description_flag = description_text.str.contains(
            review_pattern,
            case=False,
            regex=True,
            na=False,
        )

        # Focus on candidates that could enter monetary reporting.
        monetary_candidate = (
            merchandise_candidate
            & classified["transaction_category"].isin([
                "Positive-value line",
                "Cancellation-marked line",
            ])
        )

        flagged_candidate = monetary_candidate & (
            description_missing | description_flag
        )

        # Display flagged code-description combinations.
        candidate_review = pd.DataFrame({
            "stock_code": stock_text,
            "description": description_text,
            "transaction_category": classified["transaction_category"],
        })

        candidate_review_summary = (
            candidate_review.loc[flagged_candidate]
            .groupby(
                ["stock_code", "description", "transaction_category"],
                dropna=False,
            )
            .size()
            .rename("line_count")
            .reset_index()
            .sort_values("line_count", ascending=False)
        )

        print("\nMonetary candidate lines flagged for description review")
        print(int(flagged_candidate.sum()))

        print("\nFlagged candidate descriptions")
        print(candidate_review_summary.head(40).to_string(index=False))

        # Verify that the review summary accounts for every flag.
        assert candidate_review_summary["line_count"].sum() == (
            flagged_candidate.sum()
        )

        print("\nDescription review reconciled. No classifications changed.")

                # Define the monetary merchandise reporting scope.
        merchandise_scope = (
            merchandise_candidate
            & ~description_missing
            & classified["transaction_category"].isin([
                "Positive-value line",
                "Cancellation-marked line",
            ])
        )

        # Reconcile eligible source lines before calculating amounts.
        assert int(merchandise_scope.sum()) == 536465

        # Calculate line amounts in integer pence.
        # Round each quantity-times-price amount to the nearest penny.
        merchandise_lines = classified.loc[merchandise_scope].copy()

        merchandise_lines["line_amount_pence"] = [
            int(
                (
                    Decimal(str(qty))
                    * Decimal(str(unit_price))
                    * Decimal("100")
                ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            )
            for qty, unit_price in merchandise_lines[
                ["Quantity", "UnitPrice"]
            ].itertuples(index=False, name=None)
        ]

        # Summarize positive and cancellation-marked amounts separately.
        merchandise_summary = (
            merchandise_lines.groupby("transaction_category")
            .agg(
                source_lines=("line_amount_pence", "size"),
                signed_amount_pence=("line_amount_pence", "sum"),
            )
            .reindex([
                "Positive-value line",
                "Cancellation-marked line",
            ])
        )

        merchandise_summary["signed_amount_gbp"] = (
            merchandise_summary["signed_amount_pence"] / 100
        )

        print("\nRecorded merchandise amounts")
        print(
            merchandise_summary[
                ["source_lines", "signed_amount_gbp"]
            ].to_string(float_format=lambda value: f"{value:,.2f}")
        )

        # Calculate the signed difference within this defined scope.
        net_merchandise_pence = int(
            merchandise_summary["signed_amount_pence"].sum()
        )

        print("\nRecorded net merchandise amount, GBP")
        print(f"{Decimal(net_merchandise_pence) / 100:,.2f}")

        # Report retained exact repeats within the merchandise scope.
        retained_repeat_lines = extra_duplicates.loc[
            merchandise_lines.index
        ]

        print("\nExtra exact-repeat merchandise lines retained")
        print(int(retained_repeat_lines.sum()))

        print(
            "\nScope excludes non-merchandise and unresolved entries. "
            "Exact repeated source rows remain included."
        )

                # Measure the effect of removing extra exact repeats.
        repeat_impact = (
            merchandise_lines.loc[retained_repeat_lines]
            .groupby("transaction_category")
            .agg(
                extra_repeat_lines=("line_amount_pence", "size"),
                repeat_amount_pence=("line_amount_pence", "sum"),
            )
            .reindex(
                ["Positive-value line", "Cancellation-marked line"],
                fill_value=0,
            )
        )

        # Compare retained-row totals with a deduplicated scenario.
        duplicate_sensitivity = merchandise_summary[
            ["source_lines", "signed_amount_pence"]
        ].join(repeat_impact)

        duplicate_sensitivity["deduplicated_lines"] = (
            duplicate_sensitivity["source_lines"]
            - duplicate_sensitivity["extra_repeat_lines"]
        )

        duplicate_sensitivity["deduplicated_amount_pence"] = (
            duplicate_sensitivity["signed_amount_pence"]
            - duplicate_sensitivity["repeat_amount_pence"]
        )

        # Display amounts in pounds while keeping integer-pence totals.
        for name in [
            "signed_amount",
            "repeat_amount",
            "deduplicated_amount",
        ]:
            duplicate_sensitivity[f"{name}_gbp"] = (
                duplicate_sensitivity[f"{name}_pence"] / 100
            )

        print("\nExact-repeat sensitivity by transaction category")
        print(
            duplicate_sensitivity[
                [
                    "extra_repeat_lines",
                    "signed_amount_gbp",
                    "repeat_amount_gbp",
                    "deduplicated_amount_gbp",
                ]
            ].to_string(float_format=lambda value: f"{value:,.2f}")
        )

        # Independently reconcile the deduplicated scenario.
        deduplicated_merchandise = merchandise_lines.loc[
            ~retained_repeat_lines
        ]

        deduplicated_net_pence = int(
            deduplicated_merchandise["line_amount_pence"].sum()
        )
        repeat_net_pence = int(
            repeat_impact["repeat_amount_pence"].sum()
        )

        assert (
            net_merchandise_pence - repeat_net_pence
            == deduplicated_net_pence
        )

        print("\nNet merchandise duplicate sensitivity, GBP")
        print(
            f"All source rows: "
            f"{Decimal(net_merchandise_pence) / 100:,.2f}"
        )
        print(
            f"Extra repeats removed: "
            f"{Decimal(deduplicated_net_pence) / 100:,.2f}"
        )
        print(
            f"Signed difference attributable to extra repeats: "
            f"{Decimal(repeat_net_pence) / 100:,.2f}"
        )

        print("\nSensitivity checks passed. Source data unchanged.")

                # Inspect customer IDs without changing source values.
        customer_text = retail["CustomerID"].astype("string").str.strip()

        customer_missing = (
            customer_text.isna()
            | customer_text.fillna("").eq("")
        )

        customer_numeric = pd.to_numeric(
            customer_text,
            errors="coerce",
        )

        # Separate missing, invalid, and valid identifiers.
        customer_finite = (
            customer_numeric.notna()
            & ~customer_numeric.isin([
                float("inf"), float("-inf"),
            ])
        )

        customer_valid = (
            ~customer_missing
            & customer_finite
            & customer_numeric.gt(0)
            & customer_numeric.mod(1).eq(0)
        )

        customer_invalid = ~customer_missing & ~customer_valid

        print("\nCustomer-ID audit")
        print(pd.Series({
            "missing": int(customer_missing.sum()),
            "invalid_nonmissing": int(customer_invalid.sum()),
            "valid": int(customer_valid.sum()),
        }))

        # Confirm that every source line has one ID status.
        assert (
            customer_missing.astype(int)
            + customer_invalid.astype(int)
            + customer_valid.astype(int)
        ).eq(1).all()

        print("\nInvalid customer-ID examples")
        print(
            retail.loc[
                customer_invalid,
                ["InvoiceNo", "CustomerID", "Country"],
            ].head(20).to_string(index=False)
        )

        # Normalize valid IDs as text and preserve missing values.
        normalized_customer_id = pd.Series(
            pd.NA,
            index=retail.index,
            dtype="string",
        )

        normalized_customer_id.loc[customer_valid] = (
            customer_numeric.loc[customer_valid]
            .astype("int64")
            .astype("string")
        )

        classified["customer_id"] = normalized_customer_id

        classified["customer_id_status"] = "Missing"
        classified.loc[
            customer_invalid, "customer_id_status"
        ] = "Invalid"
        classified.loc[
            customer_valid, "customer_id_status"
        ] = "Valid"

        # Apply ID status to the existing merchandise view.
        merchandise_lines["customer_id"] = (
            normalized_customer_id.loc[merchandise_lines.index]
        )
        merchandise_lines["customer_id_status"] = (
            classified.loc[
                merchandise_lines.index,
                "customer_id_status",
            ]
        )

        # Report merchandise coverage without excluding any lines.
        customer_coverage = (
            merchandise_lines.groupby("customer_id_status")
            .agg(
                source_lines=("line_amount_pence", "size"),
                signed_amount_pence=("line_amount_pence", "sum"),
            )
            .reindex(["Valid", "Missing", "Invalid"], fill_value=0)
        )

        customer_coverage["signed_amount_gbp"] = (
            customer_coverage["signed_amount_pence"] / 100
        )

        print("\nMerchandise coverage by customer-ID status")
        print(
            customer_coverage[
                ["source_lines", "signed_amount_gbp"]
            ].to_string(float_format=lambda value: f"{value:,.2f}")
        )

        # Reconcile coverage to the unchanged merchandise totals.
        assert customer_coverage["source_lines"].sum() == (
            len(merchandise_lines)
        )
        assert customer_coverage["signed_amount_pence"].sum() == (
            net_merchandise_pence
        )

        print("\nDistinct valid IDs in the merchandise view")
        print(merchandise_lines["customer_id"].nunique())

        print(
            "\nCustomer coverage reconciles. "
            "Missing IDs remain in merchandise totals."
        )

                # Limit customer-linked reporting to valid identifiers.
        linked_merchandise = merchandise_lines.loc[
            merchandise_lines["customer_id_status"].eq("Valid")
        ].copy()

        # Identify customers with positive merchandise activity.
        purchasing_ids = set(
            linked_merchandise.loc[
                linked_merchandise["transaction_category"].eq(
                    "Positive-value line"
                ),
                "customer_id",
            ]
        )

        # Identify customers with cancellation-marked activity.
        cancellation_ids = set(
            linked_merchandise.loc[
                linked_merchandise["transaction_category"].eq(
                    "Cancellation-marked line"
                ),
                "customer_id",
            ]
        )

        # Define mutually exclusive customer activity groups.
        positive_only_ids = purchasing_ids - cancellation_ids
        both_activity_ids = purchasing_ids & cancellation_ids
        cancellation_only_ids = cancellation_ids - purchasing_ids

        print("\nCustomer activity groups")
        print(pd.Series({
            "positive_only": len(positive_only_ids),
            "positive_and_cancellation": len(both_activity_ids),
            "cancellation_only": len(cancellation_only_ids),
            "all_linked_customers": (
                linked_merchandise["customer_id"].nunique()
            ),
            "purchasing_customers": len(purchasing_ids),
        }))

        # Reconcile customer groups to all linked identifiers.
        all_linked_ids = set(linked_merchandise["customer_id"])

        assert purchasing_ids | cancellation_ids == all_linked_ids
        assert (
            len(positive_only_ids)
            + len(both_activity_ids)
            + len(cancellation_only_ids)
            == len(all_linked_ids)
        )

        # Summarize cancellation-only customers separately.
        cancellation_only_lines = linked_merchandise.loc[
            linked_merchandise["customer_id"].isin(
                cancellation_only_ids
            )
        ]

        print("\nCancellation-only customer activity")
        print(pd.Series({
            "customers": len(cancellation_only_ids),
            "source_lines": len(cancellation_only_lines),
            "signed_amount_gbp": (
                cancellation_only_lines["line_amount_pence"].sum()
                / 100
            ),
        }))

        print("\nCustomer activity groups reconcile.")

                # Separate positive and cancellation-marked amounts.
        customer_work = linked_merchandise.copy()

        positive_line = customer_work["transaction_category"].eq(
            "Positive-value line"
        )
        cancellation_line = customer_work["transaction_category"].eq(
            "Cancellation-marked line"
        )

        # Keep amounts in integer pence.
        customer_work["positive_amount_pence"] = (
            customer_work["line_amount_pence"].where(positive_line, 0)
        )
        customer_work["cancellation_amount_pence"] = (
            customer_work["line_amount_pence"].where(
                cancellation_line, 0
            )
        )

        customer_work["positive_line"] = positive_line.astype(int)
        customer_work["cancellation_line"] = (
            cancellation_line.astype(int)
        )

        # Aggregate to one row per valid customer.
        customer_summary = (
            customer_work.groupby("customer_id", as_index=False)
            .agg(
                source_lines=("line_amount_pence", "size"),
                positive_lines=("positive_line", "sum"),
                cancellation_lines=("cancellation_line", "sum"),
                positive_amount_pence=("positive_amount_pence", "sum"),
                cancellation_amount_pence=(
                    "cancellation_amount_pence", "sum"
                ),
                net_merchandise_pence=("line_amount_pence", "sum"),
            )
            .sort_values("customer_id")
            .reset_index(drop=True)
        )

        # Assign activity groups using line counts.
        has_positive = customer_summary["positive_lines"].gt(0)
        has_cancellation = customer_summary["cancellation_lines"].gt(0)

        customer_summary["activity_group"] = "Cancellation only"
        customer_summary.loc[
            has_positive & ~has_cancellation,
            "activity_group",
        ] = "Positive only"
        customer_summary.loc[
            has_positive & has_cancellation,
            "activity_group",
        ] = "Positive and cancellation"

        customer_summary["is_purchasing_customer"] = has_positive

        # Verify unique customers and within-customer reconciliation.
        assert customer_summary["customer_id"].notna().all()
        assert customer_summary["customer_id"].is_unique
        assert len(customer_summary) == len(all_linked_ids)

        assert (
            customer_summary["positive_lines"]
            + customer_summary["cancellation_lines"]
        ).eq(customer_summary["source_lines"]).all()

        assert (
            customer_summary["positive_amount_pence"]
            + customer_summary["cancellation_amount_pence"]
        ).eq(customer_summary["net_merchandise_pence"]).all()

        # Reconcile customer-table totals to linked source lines.
        assert customer_summary["source_lines"].sum() == (
            len(linked_merchandise)
        )
        assert customer_summary["net_merchandise_pence"].sum() == (
            linked_merchandise["line_amount_pence"].sum()
        )
        assert customer_summary["is_purchasing_customer"].sum() == (
            len(purchasing_ids)
        )

        # Summarize activity groups for review.
        customer_group_summary = (
            customer_summary.groupby("activity_group")
            .agg(
                customers=("customer_id", "size"),
                source_lines=("source_lines", "sum"),
                net_merchandise_pence=(
                    "net_merchandise_pence", "sum"
                ),
            )
        )

        customer_group_summary["net_merchandise_gbp"] = (
            customer_group_summary["net_merchandise_pence"] / 100
        )

        print("\nCustomer activity-group summary")
        print(
            customer_group_summary[
                ["customers", "source_lines", "net_merchandise_gbp"]
            ].to_string(float_format=lambda value: f"{value:,.2f}")
        )

        # Keep missing-ID merchandise outside the customer table.
        missing_id_merchandise = merchandise_lines.loc[
            merchandise_lines["customer_id_status"].eq("Missing")
        ]

        linked_total_pence = int(
            customer_summary["net_merchandise_pence"].sum()
        )
        missing_total_pence = int(
            missing_id_merchandise["line_amount_pence"].sum()
        )

        # Confirm no invalid IDs need a separate amount bucket.
        assert merchandise_lines["customer_id_status"].isin(
            ["Valid", "Missing"]
        ).all()

        assert (
            linked_total_pence + missing_total_pence
            == net_merchandise_pence
        )

        print("\nMerchandise reconciliation, GBP")
        print(f"Linked customers: {Decimal(linked_total_pence) / 100:,.2f}")
        print(f"Missing IDs:      {Decimal(missing_total_pence) / 100:,.2f}")
        print(f"All merchandise:  {Decimal(net_merchandise_pence) / 100:,.2f}")

        print("\nCustomer-table rows")
        print(len(customer_summary))

        print("\nCustomer-table checks passed. Missing IDs remain separate.")

        # Prepare coverage separately from individual customers.
        coverage_export = (
            customer_coverage[
                ["source_lines", "signed_amount_pence"]
            ]
            .reset_index()
        )

                # Store normalized invoice identifiers in working tables.
        classified["invoice_id"] = invoice_text
        merchandise_lines["invoice_id"] = invoice_text.loc[
            merchandise_lines.index
        ]

        # Inspect invoice formats without rejecting special prefixes.
        invoice_format = pd.Series(
            "Other format",
            index=retail.index,
            dtype="string",
        )

        invoice_format.loc[
            invoice_text.str.fullmatch(r"\d+", na=False)
        ] = "Digits only"

        invoice_format.loc[
            invoice_text.str.fullmatch(r"C\d+", case=False, na=False)
        ] = "C followed by digits"

        invoice_format.loc[
            invoice_text.str.fullmatch(r"A\d+", case=False, na=False)
        ] = "A followed by digits"

        print("\nInvoice formats by source line")
        print(invoice_format.value_counts())

        # Collect fields needed to inspect invoice consistency.
        invoice_work = pd.DataFrame({
            "invoice_id": invoice_text,
            "customer_id": normalized_customer_id,
            "missing_customer": customer_missing.astype(int),
            "invoice_date": retail["InvoiceDate"],
            "country": retail["Country"].astype("string").str.strip(),
        })

        # Summarize each invoice across all source lines.
        invoice_audit = (
            invoice_work.groupby("invoice_id", as_index=False)
            .agg(
                source_lines=("invoice_id", "size"),
                distinct_valid_customers=("customer_id", "nunique"),
                missing_customer_lines=("missing_customer", "sum"),
                distinct_timestamps=("invoice_date", "nunique"),
                distinct_countries=("country", "nunique"),
            )
        )

        # Flag invoices that need review before order reporting.
        invoice_conflict = (
            invoice_audit["distinct_valid_customers"].gt(1)
            | invoice_audit["distinct_timestamps"].ne(1)
            | invoice_audit["distinct_countries"].ne(1)
        )

        mixed_customer_coverage = (
            invoice_audit["distinct_valid_customers"].gt(0)
            & invoice_audit["missing_customer_lines"].gt(0)
        )

        print("\nInvoice consistency audit")
        print(pd.Series({
            "distinct_invoices": len(invoice_audit),
            "multiple_valid_customers": int(
                invoice_audit["distinct_valid_customers"].gt(1).sum()
            ),
            "multiple_or_missing_timestamps": int(
                invoice_audit["distinct_timestamps"].ne(1).sum()
            ),
            "multiple_or_missing_countries": int(
                invoice_audit["distinct_countries"].ne(1).sum()
            ),
            "mixed_valid_and_missing_customer_ids": int(
                mixed_customer_coverage.sum()
            ),
        }))

        print("\nFirst twenty invoices needing consistency review")
        print(
            invoice_audit.loc[
                invoice_conflict | mixed_customer_coverage
            ].head(20).to_string(index=False)
        )

        # Confirm the invoice summary includes every source line.
        assert invoice_audit["source_lines"].sum() == len(retail)

        print("\nInvoice audit reconciles. No order counts assigned yet.")

                # Summarize timestamp ranges for each invoice.
        invoice_timing = (
            invoice_work.groupby("invoice_id", as_index=False)
            .agg(
                source_lines=("invoice_id", "size"),
                distinct_timestamps=("invoice_date", "nunique"),
                first_timestamp=("invoice_date", "min"),
                last_timestamp=("invoice_date", "max"),
            )
        )

        # Measure the span between an invoice's recorded times.
        invoice_timing["span_minutes"] = (
            invoice_timing["last_timestamp"]
            - invoice_timing["first_timestamp"]
        ).dt.total_seconds() / 60

        invoice_timing["crosses_calendar_date"] = (
            invoice_timing["first_timestamp"].dt.normalize()
            != invoice_timing["last_timestamp"].dt.normalize()
        )

        multiple_time_invoices = invoice_timing.loc[
            invoice_timing["distinct_timestamps"].gt(1)
        ].copy()

        print("\nMultiple-timestamp invoice summary")
        print(pd.Series({
            "invoices": len(multiple_time_invoices),
            "cross_calendar_date": int(
                multiple_time_invoices[
                    "crosses_calendar_date"
                ].sum()
            ),
            "maximum_span_minutes": (
                multiple_time_invoices["span_minutes"].max()
            ),
        }))

        # Inspect the longest timestamp spans first.
        print("\nTwenty longest invoice timestamp spans")
        print(
            multiple_time_invoices.sort_values(
                ["span_minutes", "invoice_id"],
                ascending=[False, True],
            ).head(20).to_string(index=False)
        )

        # Check for missing dates separately.
        print("\nMissing source invoice dates")
        print(int(retail["InvoiceDate"].isna().sum()))

        # Reconcile to the earlier timestamp audit.
        assert len(multiple_time_invoices) == int(
            invoice_audit["distinct_timestamps"].gt(1).sum()
        )

        print("\nInvoice timing review completed. Source dates unchanged.")

                # Confirm each merchandise invoice has one transaction category.
        invoice_category_counts = (
            merchandise_lines.groupby("invoice_id")[
                "transaction_category"
            ].nunique()
        )

        assert invoice_category_counts.eq(1).all(), (
            "An invoice mixes merchandise transaction categories."
        )

        # Build one row per merchandise invoice.
        merchandise_invoice_summary = (
            merchandise_lines.groupby("invoice_id", as_index=False)
            .agg(
                transaction_category=("transaction_category", "first"),
                source_lines=("line_amount_pence", "size"),
                signed_amount_pence=("line_amount_pence", "sum"),
            )
        )

        # Use the timestamp range from all source lines on the invoice.
        merchandise_invoice_summary = (
            merchandise_invoice_summary.merge(
                invoice_timing[
                    [
                        "invoice_id",
                        "first_timestamp",
                        "last_timestamp",
                    ]
                ],
                on="invoice_id",
                how="left",
                validate="one_to_one",
            )
        )

        # Attach consistent customer and country attributes.
        invoice_attributes = (
            invoice_work.groupby("invoice_id", as_index=False)
            .agg(
                customer_id=("customer_id", "first"),
                country=("country", "first"),
            )
        )

        merchandise_invoice_summary = (
            merchandise_invoice_summary.merge(
                invoice_attributes,
                on="invoice_id",
                how="left",
                validate="one_to_one",
            )
        )

        # Label orders and cancellation documents separately.
        document_types = {
            "Positive-value line": "Positive merchandise order",
            "Cancellation-marked line": "Merchandise cancellation document",
        }

        merchandise_invoice_summary["document_type"] = (
            merchandise_invoice_summary["transaction_category"]
            .map(document_types)
        )

        # Verify invoice identity, dates, and line reconciliation.
        assert merchandise_invoice_summary["invoice_id"].is_unique
        assert merchandise_invoice_summary["document_type"].notna().all()
        assert merchandise_invoice_summary[
            ["first_timestamp", "last_timestamp"]
        ].notna().all().all()

        assert merchandise_invoice_summary["source_lines"].sum() == (
            len(merchandise_lines)
        )
        assert merchandise_invoice_summary[
            "signed_amount_pence"
        ].sum() == net_merchandise_pence

        # Summarize the two document types.
        document_summary = (
            merchandise_invoice_summary.groupby("document_type")
            .agg(
                documents=("invoice_id", "size"),
                source_lines=("source_lines", "sum"),
                signed_amount_pence=("signed_amount_pence", "sum"),
            )
        )

        document_summary["signed_amount_gbp"] = (
            document_summary["signed_amount_pence"] / 100
        )

        print("\nMerchandise document summary")
        print(
            document_summary[
                ["documents", "source_lines", "signed_amount_gbp"]
            ].to_string(float_format=lambda value: f"{value:,.2f}")
        )

        print("\nMerchandise invoices with missing customer IDs")
        print(int(
            merchandise_invoice_summary["customer_id"].isna().sum()
        ))

        print(
            "\nInvoice-table checks passed. "
            "Orders and cancellation documents remain separate."
        )

                # Separate customer-linked invoice documents.
        linked_invoices = merchandise_invoice_summary.loc[
            merchandise_invoice_summary["customer_id"].notna()
        ].copy()

        linked_invoices["positive_order"] = (
            linked_invoices["document_type"]
            .eq("Positive merchandise order")
            .astype(int)
        )

        linked_invoices["cancellation_document"] = (
            linked_invoices["document_type"]
            .eq("Merchandise cancellation document")
            .astype(int)
        )

        # Count invoice documents for each valid customer.
        customer_document_counts = (
            linked_invoices.groupby("customer_id", as_index=False)
            .agg(
                positive_orders=("positive_order", "sum"),
                cancellation_documents=("cancellation_document", "sum"),
            )
        )

        # Add counts without creating customers for missing IDs.
        customer_summary_with_orders = customer_summary.merge(
            customer_document_counts,
            on="customer_id",
            how="left",
            validate="one_to_one",
        )

        count_columns = ["positive_orders", "cancellation_documents"]

        assert customer_summary_with_orders[
            count_columns
        ].notna().all().all()

        # Reconcile counts to customer-linked invoice documents.
        assert customer_summary_with_orders["positive_orders"].sum() == (
            linked_invoices["positive_order"].sum()
        )
        assert customer_summary_with_orders[
            "cancellation_documents"
        ].sum() == linked_invoices["cancellation_document"].sum()

        assert customer_summary_with_orders[
            "positive_orders"
        ].gt(0).equals(
            customer_summary_with_orders["is_purchasing_customer"]
        )

        assert len(customer_summary_with_orders) == 4362

        # Split document coverage without grouping missing IDs as a customer.
        invoice_coverage_work = merchandise_invoice_summary.copy()
        invoice_coverage_work["customer_id_status"] = "Valid"

        invoice_coverage_work.loc[
            invoice_coverage_work["customer_id"].isna(),
            "customer_id_status",
        ] = "Missing"

        invoice_customer_coverage = (
            invoice_coverage_work.groupby(
                ["document_type", "customer_id_status"]
            )
            .agg(
                documents=("invoice_id", "size"),
                signed_amount_pence=("signed_amount_pence", "sum"),
            )
        )

        print("\nInvoice coverage by customer-ID status")
        print(invoice_customer_coverage.to_string())

        # Describe purchasing-customer frequency only.
        purchasing_customer_rows = customer_summary_with_orders.loc[
            customer_summary_with_orders["positive_orders"].gt(0)
        ]

        print("\nPurchasing-customer order frequency")
        print(pd.Series({
            "purchasing_customers": len(purchasing_customer_rows),
            "one_order": int(
                purchasing_customer_rows["positive_orders"].eq(1).sum()
            ),
            "two_or_more_orders": int(
                purchasing_customer_rows["positive_orders"].ge(2).sum()
            ),
            "maximum_orders": int(
                purchasing_customer_rows["positive_orders"].max()
            ),
        }))

        # Confirm that all invoice documents remain accounted for.
        assert invoice_customer_coverage["documents"].sum() == (
            len(merchandise_invoice_summary)
        )

        print("\nCustomer order-frequency checks passed.")

                # Prepare eligible lines with source-row traceability.
        merchandise_line_export = pd.DataFrame(
            index=merchandise_lines.index
        )

        # Excel row 1 contains headers, so data begins at row 2.
        merchandise_line_export["source_excel_row"] = (
            merchandise_lines.index + 2
        ).astype("int64")

        merchandise_line_export["invoice_id"] = (
            merchandise_lines["invoice_id"].astype("string")
        )
        merchandise_line_export["customer_id"] = (
            merchandise_lines["customer_id"].astype("string")
        )
        merchandise_line_export["customer_id_status"] = (
            merchandise_lines["customer_id_status"].astype("string")
        )
        merchandise_line_export["stock_code"] = (
            stock_text.loc[merchandise_lines.index].astype("string")
        )
        merchandise_line_export["transaction_category"] = (
            merchandise_lines["transaction_category"].astype("string")
        )
        merchandise_line_export["product_treatment"] = (
            merchandise_lines["product_treatment"].astype("string")
        )
        merchandise_line_export["line_timestamp"] = (
            merchandise_lines["InvoiceDate"]
        )
        merchandise_line_export["country"] = (
            merchandise_lines["Country"].astype("string").str.strip()
        )
        merchandise_line_export["line_amount_pence"] = (
            merchandise_lines["line_amount_pence"].astype("int64")
        )
        merchandise_line_export["is_extra_exact_repeat"] = (
            extra_duplicates.loc[merchandise_lines.index].astype(bool)
        )

        # Preserve invoice timing based on all original source lines.
        source_invoice_timing = invoice_timing[
            ["invoice_id", "first_timestamp", "last_timestamp"]
        ].rename(columns={
            "first_timestamp": "source_invoice_first_timestamp",
            "last_timestamp": "source_invoice_last_timestamp",
        })

        merchandise_line_export = merchandise_line_export.merge(
            source_invoice_timing,
            on="invoice_id",
            how="left",
            validate="many_to_one",
        ).sort_values("source_excel_row").reset_index(drop=True)

        # Check row identity, amounts, and retained repeats.
        assert len(merchandise_line_export) == 536465
        assert merchandise_line_export["source_excel_row"].is_unique
        assert merchandise_line_export["invoice_id"].nunique() == 23195
        assert merchandise_line_export["line_amount_pence"].sum() == (
            net_merchandise_pence
        )
        assert merchandise_line_export[
            "is_extra_exact_repeat"
        ].sum() == 5257

        # Check customer IDs remain missing on the correct lines.
        assert merchandise_line_export["customer_id"].isna().sum() == (
            131586
        )
                # Compare missing-ID flags without requiring identical dtypes.
        actual_missing = merchandise_line_export["customer_id"].isna()
        labeled_missing = (
            merchandise_line_export["customer_id_status"].eq("Missing")
        )

        # Missing status labels must not pass silently.
        assert labeled_missing.notna().all()

        pd.testing.assert_series_equal(
            actual_missing,
            labeled_missing,
            check_names=False,
            check_dtype=False,
            check_exact=True,
        )

        # Check source line times lie inside their invoice time range.
        assert merchandise_line_export["line_timestamp"].ge(
            merchandise_line_export["source_invoice_first_timestamp"]
        ).all()
        assert merchandise_line_export["line_timestamp"].le(
            merchandise_line_export["source_invoice_last_timestamp"]
        ).all()

        # Reconcile both transaction categories separately.
        line_category_check = (
            merchandise_line_export.groupby("transaction_category")
            .agg(
                source_lines=("line_amount_pence", "size"),
                signed_amount_pence=("line_amount_pence", "sum"),
            )
            .sort_index()
        )

                # Compare category labels and exact totals across string dtypes.
        pd.testing.assert_frame_equal(
            line_category_check,
            merchandise_summary[
                ["source_lines", "signed_amount_pence"]
            ].sort_index(),
            check_dtype=False,
            check_index_type=False,
            check_exact=True,
        )

        # Reconcile valid and missing customer coverage separately.
        line_customer_check = (
            merchandise_line_export.groupby("customer_id_status")
            .agg(
                source_lines=("line_amount_pence", "size"),
                signed_amount_pence=("line_amount_pence", "sum"),
            )
            .reindex(customer_coverage.index, fill_value=0)
        )

                # Compare customer coverage without requiring identical index dtypes.
        pd.testing.assert_frame_equal(
            line_customer_check,
            customer_coverage[
                ["source_lines", "signed_amount_pence"]
            ],
            check_dtype=False,
            check_index_type=False,
            check_exact=True,
        )

        # Final exports: complete tables and exact-pence amounts.
        customer_summary = customer_summary_with_orders.copy()

        # Prepare invoice coverage as a flat reporting table.
        invoice_coverage_export = (
            invoice_customer_coverage.reset_index()
        )

        # Create output folders after preparing all reporting tables.
        results_dir = project_dir / "results"
        metadata_dir = project_dir / "metadata"
        results_dir.mkdir(exist_ok=True)
        metadata_dir.mkdir(exist_ok=True)

        customer_file = results_dir / "customer_summary.csv"
        coverage_file = results_dir / "merchandise_customer_coverage.csv"
        mapping_file = metadata_dir / "product-code-treatment.csv"
        invoice_file = results_dir / "merchandise_invoice_summary.csv"
        invoice_coverage_file = (
            results_dir / "merchandise_invoice_customer_coverage.csv"
        )

        # Write each final file once.
        customer_summary.to_csv(customer_file, index=False)
        coverage_export.to_csv(coverage_file, index=False)
        merchandise_invoice_summary.to_csv(invoice_file, index=False)
        invoice_coverage_export.to_csv(
            invoice_coverage_file,
            index=False,
        )
        mapping_export = product_mapping.sort_values("stock_code")
        mapping_export.to_csv(mapping_file, index=False)

                # Save the typed merchandise-line dataset.
        processed_dir = project_dir / "data" / "processed"
        processed_dir.mkdir(parents=True, exist_ok=True)
        parquet_file = processed_dir / "merchandise_lines.parquet"

        merchandise_line_export.to_parquet(
            parquet_file,
            engine="pyarrow",
            compression="snappy",
            index=False,
        )

        # Compare every saved field with the prepared table.
        saved_lines = pd.read_parquet(
            parquet_file,
            engine="pyarrow",
        )

        pd.testing.assert_frame_equal(
            saved_lines,
            merchandise_line_export,
            check_exact=True,
        )

        # Verify exact money and nullable customer identifiers.
        assert saved_lines["line_amount_pence"].dtype == "int64"
        assert saved_lines["line_amount_pence"].sum() == 979270888
        assert saved_lines["customer_id"].isna().sum() == 131586

        print("\nMerchandise Parquet verified")
        print(f"Eligible lines: {len(saved_lines):,}")
        print(f"Missing customer IDs: {saved_lines['customer_id'].isna().sum():,}")
        print("Signed amount: 979,270,888 pence")
        print("Cancellation categories and exact-repeat flags preserved.")

        # Read identifiers as text and timestamps as dates.
        saved_customers = pd.read_csv(
            customer_file,
            dtype={"customer_id": "string"},
        )

        saved_invoices = pd.read_csv(
            invoice_file,
            dtype={
                "invoice_id": "string",
                "customer_id": "string",
            },
            parse_dates=["first_timestamp", "last_timestamp"],
        )

        saved_invoice_coverage = pd.read_csv(invoice_coverage_file)
        saved_coverage = pd.read_csv(coverage_file)
        saved_mapping = pd.read_csv(
            mapping_file,
            dtype={"stock_code": "string"},
        )

        # Verify all exported values.
        for saved, expected in [
            (saved_customers, customer_summary),
            (saved_coverage, coverage_export),
            (saved_invoices, merchandise_invoice_summary),
            (saved_invoice_coverage, invoice_coverage_export),
            (saved_mapping, mapping_export),
        ]:
            pd.testing.assert_frame_equal(
                saved.reset_index(drop=True),
                expected.reset_index(drop=True),
                check_dtype=False,
                check_exact=True,
            )

        # Check unique identifiers and missing-ID coverage.
        assert saved_customers["customer_id"].is_unique
        assert saved_customers["customer_id"].notna().all()
        assert len(saved_customers) == 4362
        assert saved_invoices["invoice_id"].is_unique
        assert saved_invoices["customer_id"].isna().sum() == 1410
        assert saved_mapping["stock_code"].is_unique
        assert len(saved_mapping) == 32

        # Reconcile customer lines and amounts to valid-ID coverage.
        coverage_by_status = saved_coverage.set_index("customer_id_status")
        assert saved_customers["source_lines"].sum() == (
            coverage_by_status.loc["Valid", "source_lines"]
        )
        assert saved_customers["net_merchandise_pence"].sum() == (
            coverage_by_status.loc["Valid", "signed_amount_pence"]
        )
        assert saved_coverage["source_lines"].sum() == len(merchandise_lines)
        assert saved_coverage["signed_amount_pence"].sum() == (
            net_merchandise_pence
        )

        # Reconcile exported invoice and coverage totals.
        assert saved_invoices["signed_amount_pence"].sum() == (
            net_merchandise_pence
        )
        assert saved_invoice_coverage["signed_amount_pence"].sum() == (
            net_merchandise_pence
        )
        assert saved_invoice_coverage["documents"].sum() == (
            len(saved_invoices)
        )

        # Verify customer-linked purchase frequency.
        assert saved_customers["positive_orders"].sum() == 18402
        assert saved_customers["positive_orders"].gt(0).sum() == 4334

        print("\nVerified final exports")
        print(f"customer_summary.csv: {len(saved_customers):,} rows")
        print(
            "merchandise_customer_coverage.csv: "
            f"{len(saved_coverage):,} rows"
        )
        print(
            "merchandise_invoice_summary.csv: "
            f"{len(saved_invoices):,} rows"
        )
        print(
            "merchandise_invoice_customer_coverage.csv: "
            f"{len(saved_invoice_coverage):,} rows"
        )
        print(f"product-code-treatment.csv: {len(saved_mapping):,} rows")

        print(
            "\nAll final exports verified. "
            "Missing IDs and cancellation documents remain separate."
        )
