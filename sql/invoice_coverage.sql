-- Keep missing customer IDs separate.
SELECT
    document_type,
    CASE
        WHEN customer_id IS NULL THEN 'Missing'
        ELSE 'Valid'
    END AS customer_id_status,
    COUNT(*) AS documents,
    CAST(SUM(source_lines) AS BIGINT) AS source_lines,
    CAST(SUM(signed_amount_pence) AS BIGINT) AS signed_amount_pence
FROM merchandise_invoices
GROUP BY
    document_type,
    customer_id_status
ORDER BY
    document_type,
    customer_id_status;