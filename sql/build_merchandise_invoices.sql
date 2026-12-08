-- Aggregate eligible lines into invoice documents.
SELECT
    invoice_id,
    MIN(transaction_category) AS transaction_category,
    COUNT(*) AS source_lines,
    CAST(SUM(line_amount_pence) AS BIGINT) AS signed_amount_pence,

    -- Preserve timing established from all original invoice lines.
    MIN(source_invoice_first_timestamp) AS first_timestamp,
    MAX(source_invoice_last_timestamp) AS last_timestamp,

    -- All-null customer groups remain NULL.
    MIN(customer_id) AS customer_id,
    MIN(country) AS country,

    CASE MIN(transaction_category)
        WHEN 'Positive-value line'
            THEN 'Positive merchandise order'
        WHEN 'Cancellation-marked line'
            THEN 'Merchandise cancellation document'
    END AS document_type
FROM merchandise_lines
GROUP BY invoice_id
ORDER BY invoice_id;