-- Read exact amounts and line counts from the SQL invoice export.
WITH invoice_values AS (
    SELECT
        customer_id,
        document_type,
        CAST(source_lines AS BIGINT) AS source_lines,
        CAST(signed_amount_pence AS BIGINT) AS amount_pence
    FROM invoice_source
),
customer_totals AS (
    SELECT
        customer_id,
        SUM(source_lines) AS source_lines,

        SUM(CASE
            WHEN document_type = 'Positive merchandise order'
            THEN source_lines ELSE 0
        END) AS positive_lines,

        SUM(CASE
            WHEN document_type = 'Merchandise cancellation document'
            THEN source_lines ELSE 0
        END) AS cancellation_lines,

        SUM(CASE
            WHEN document_type = 'Positive merchandise order'
            THEN amount_pence ELSE 0
        END) AS positive_amount_pence,

        SUM(CASE
            WHEN document_type = 'Merchandise cancellation document'
            THEN amount_pence ELSE 0
        END) AS cancellation_amount_pence,

        SUM(amount_pence) AS net_merchandise_pence,

        COUNT(*) FILTER (
            WHERE document_type = 'Positive merchandise order'
        ) AS positive_orders,

        COUNT(*) FILTER (
            WHERE document_type = 'Merchandise cancellation document'
        ) AS cancellation_documents

    FROM invoice_values
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
)
SELECT
    customer_id,
    source_lines,
    positive_lines,
    cancellation_lines,
    positive_amount_pence,
    cancellation_amount_pence,
    net_merchandise_pence,

    CASE
        WHEN positive_orders > 0 AND cancellation_documents > 0
            THEN 'Positive and cancellation'
        WHEN positive_orders > 0
            THEN 'Positive only'
        ELSE 'Cancellation only'
    END AS activity_group,

    positive_orders > 0 AS is_purchasing_customer,
    positive_orders,
    cancellation_documents

FROM customer_totals
ORDER BY customer_id;
