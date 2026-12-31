-- Quantos documentos e seções vigentes cada área mantém? (junta as duas tabelas)
SELECT d.area_responsavel,
       COUNT(DISTINCT d.doc_id) AS documentos,
       COUNT(*) AS secoes
FROM documentos d
JOIN chunks c ON c.doc_id = d.doc_id
WHERE c.status = 'vigente'
GROUP BY d.area_responsavel
ORDER BY secoes DESC, d.area_responsavel;
