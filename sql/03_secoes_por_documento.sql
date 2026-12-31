-- Quantas seções cada documento tem?
SELECT doc_id, status, COUNT(*) AS secoes
FROM chunks
GROUP BY doc_id, status
ORDER BY doc_id;
