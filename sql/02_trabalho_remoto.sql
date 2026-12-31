-- O que cada documento diz sobre trabalho remoto, e ele ainda vale? (junta as duas tabelas)
SELECT d.doc_id, d.versao, c.status, c.secao, c.texto
FROM documentos d
JOIN chunks c ON c.doc_id = d.doc_id
WHERE LOWER(c.texto) LIKE '%remot%'
ORDER BY c.status DESC, d.doc_id, c.secao;
