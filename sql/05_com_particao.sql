-- Mesma consulta do arquivo 04, com o filtro de partição
SELECT COUNT(*) AS secoes, SUM(LENGTH(texto)) AS caracteres
FROM chunks
WHERE status = 'vigente';
