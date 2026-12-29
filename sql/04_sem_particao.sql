-- Mesma consulta do arquivo 05, sem o filtro de partição
SELECT COUNT(*) AS secoes, SUM(LENGTH(texto)) AS caracteres
FROM chunks;
