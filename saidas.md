# Saídas e evidências: Desafio 1

## Parte 0: setup

### Bucket e prefixos

- Região: `us-east-2`
- Bucket: `horizonte-tech-datalake-diogo-sep26`
- Prefixos:
  - `raw/`: dado original, como foi recebido.
  - `trusted/`: dado validado. Os registros de ingestão ficam em `trusted/ingestao/`.
  - `refined/`: dado pronto para consumo.
- Segurança: acesso público bloqueado e criptografia AES256 ativa.

### Política IAM da função Lambda

Arquivo: `infra/iam_policy_lambda.json`

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LerZonaRaw",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::horizonte-tech-datalake-diogo-sep26/raw/*"
    },
    {
      "Sid": "GravarMetadados",
      "Effect": "Allow",
      "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::horizonte-tech-datalake-diogo-sep26/trusted/ingestao/*"
    },
    {
      "Sid": "EscreverLogs",
      "Effect": "Allow",
      "Action": ["logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:us-east-2:099840429493:log-group:/aws/lambda/horizonte-tech-ingestao-raw:*"
    }
  ]
}
```

### Justificativa de cada permissão

| Ação | Recurso | Por que é necessária |
| --- | --- | --- |
| `s3:GetObject` | `raw/*` | A Lambda precisa ler o arquivo que chegou para registrar os metadados dele. |
| `s3:PutObject` | `trusted/ingestao/*` | A Lambda grava um registro com os metadados de cada arquivo recebido. |
| `logs:CreateLogStream` | grupo de logs da própria Lambda | A Lambda precisa criar o fluxo de log onde as execuções são registradas. |
| `logs:PutLogEvents` | grupo de logs da própria Lambda | A Lambda precisa escrever as linhas de log no CloudWatch, que comprovam cada execução. |

### Teste de acesso negado

O teste foi executado pela Lambda `horizonte-tech-ingestao-raw`, com o papel `horizonte-tech-lambda-ingestao-role`. O código está em `src/teste_acesso_negado.py`.

- Gravar em `trusted/ingestao/`: permitido, porque a política libera `s3:PutObject` nesse prefixo.
- Gravar em `refined/`: negado, porque a política não libera gravação nessa zona.
- Apagar em `raw/`: negado, porque a política não tem a ação `s3:DeleteObject`.

A ação permitida serve de controle: mostra que o papel funciona e que as outras duas falharam por causa da política.

Resultado da execução:

```json
[
    {
        "acao": "s3:PutObject",
        "chave": "trusted/ingestao/teste.txt",
        "resultado": "PERMITIDO"
    },
    {
        "acao": "s3:PutObject",
        "chave": "refined/teste.txt",
        "resultado": "NEGADO",
        "codigo": "AccessDenied",
        "mensagem": "User: arn:aws:sts::099840429493:assumed-role/horizonte-tech-lambda-ingestao-role/horizonte-tech-ingestao-raw is not authorized to perform: s3:PutObject on resource: \"arn:aws:s3:::horizonte-tech-datalake-diogo-sep26/refined/teste.txt\" because no identity-based policy allows the s3:PutObject action"
    },
    {
        "acao": "s3:DeleteObject",
        "chave": "raw/teste.txt",
        "resultado": "NEGADO",
        "codigo": "AccessDenied",
        "mensagem": "User: arn:aws:sts::099840429493:assumed-role/horizonte-tech-lambda-ingestao-role/horizonte-tech-ingestao-raw is not authorized to perform: s3:DeleteObject on resource: \"arn:aws:s3:::horizonte-tech-datalake-diogo-sep26/raw/teste.txt\" because no identity-based policy allows the s3:DeleteObject action"
    }
]
```

## Parte 1: ingestão por evento

### Configuração do evento

- Evento: `s3:ObjectCreated:*`, somente para o prefixo `raw/`
- Destino: Lambda `horizonte-tech-ingestao-raw`
- Configuração: `infra/evento_s3.json`
- Código: `src/ingestao_raw.py`

Por que filtrar por `raw/`: a Lambda grava os registros em `trusted/ingestao/`, no mesmo bucket. Sem o filtro, cada registro gravado acionaria a Lambda de novo, em um loop infinito e com custo. Com o filtro, só os arquivos que chegam em `raw/` disparam a função.

### Log da execução

Grupo de logs: `/aws/lambda/horizonte-tech-ingestao-raw`

```text
{"situacao": "registrado", "arquivo": "raw/metadados.csv", "tamanho_bytes": 1402, "recebido_em": "2026-12-29T17:40:00+00:00", "etag": "781eb59c9ab2d8d974ed6f71365f1b84"}
```

### Registro de cada arquivo

Foram enviados 13 arquivos (`metadados.csv` e 12 documentos), e cada um gerou um registro. A lista abaixo foi obtida depois do reenvio:

```text
2026-12-29 14:41:16        167 trusted/ingestao/corpus/FAQ-001_perguntas_frequentes.md/45a557936bf519406207b946cc5de729.json
2026-12-29 14:41:16        157 trusted/ingestao/corpus/POL-001_onboarding.md/81d12cf8e5d5bcf69108e7c6d8ee4262.json
2026-12-29 14:41:15        153 trusted/ingestao/corpus/POL-002_ferias.md/935e494ab8a0e0d9dd754a420f549b01.json
2026-12-29 14:41:16        157 trusted/ingestao/corpus/POL-003_beneficios.md/408d27c47ead02650082a089ade3f847.json
2026-12-29 14:41:16        170 trusted/ingestao/corpus/POL-004_home_office_v1_REVOGADA.md/35ecbb0b2206e8cdf921760f944daa20.json
2026-12-29 14:41:16        166 trusted/ingestao/corpus/POL-005_trabalho_hibrido_v2.md/f547bd5eecc00772f471d58244009f0c.json
2026-12-29 14:41:16        156 trusted/ingestao/corpus/POL-006_reembolso.md/c311b8bd53f124a4b1eeae9a0f1da0ff.json
2026-12-29 14:41:16        167 trusted/ingestao/corpus/POL-007_avaliacao_desempenho.md/d85eec9c4b3952cbc3c73af35c7c1b59.json
2026-12-29 14:41:16        159 trusted/ingestao/corpus/POL-008_desligamento.md/525ad874cdf77381ac2e657c2c201568.json
2026-12-29 14:41:16        167 trusted/ingestao/corpus/POL-009_seguranca_informacao.md/a458e6d9dddfc5057777a8c52c4f3fcc.json
2026-12-29 14:41:16        158 trusted/ingestao/corpus/POL-010_treinamento.md/45831ef1a1c300a4aba734faa5f13abc.json
2026-12-29 14:41:16        161 trusted/ingestao/corpus/POL-011_codigo_conduta.md/e563626cd6332b8133e079c3fe9f5b27.json
2026-12-29 14:40:02        143 trusted/ingestao/metadados.csv/781eb59c9ab2d8d974ed6f71365f1b84.json

Total Objects: 13
   Total Size: 2081
```

### Reprocessamento

O `metadados.csv` foi reenviado sem alteração. Log do reenvio:

```text
{"situacao": "ja_registrado", "arquivo": "raw/metadados.csv", "tamanho_bytes": 1402, "recebido_em": "2026-12-29T17:43:26+00:00", "etag": "781eb59c9ab2d8d974ed6f71365f1b84"}
```

Essa linha apareceu em duas execuções da Lambda, e nenhuma delas criou um novo registro.

| Momento | Registros | Gravação do registro de `metadados.csv` |
| --- | --- | --- |
| Antes do reenvio | 13 | 29/12/2026 14:40:02 |
| Depois do reenvio | 13 | 29/12/2026 14:40:02 |

Os horários da tabela e da lista estão no horário de Brasília. Os do log estão em UTC, três horas à frente.

Por que não duplica: o nome do registro contém o `etag`, que identifica o conteúdo do arquivo e só muda se o conteúdo mudar. O mesmo arquivo gera sempre o mesmo nome. Como a gravação usa `IfNoneMatch="*"`, o S3 recusa um nome que já existe, e a Lambda anota `ja_registrado` no log. A data não serviria para isso, porque muda a cada envio.

## Parte 2: catálogo e consultas

### Tabelas e esquema

Banco no Glue Data Catalog: `horizonte_tech`. As tabelas são montadas por `src/montar_tabelas.py`, que lê a zona `raw` e grava em Parquet na zona `trusted`. O registro no catálogo foi feito por SQL, com `sql/00_criar_tabelas.sql`, sem crawler.

| Tabela | Linhas | Local | Colunas |
| --- | --- | --- | --- |
| `documentos` | 12 | `trusted/documentos/` | `doc_id`, `titulo`, `area_responsavel`, `versao`, `status` e `arquivo` (string), `vigencia_inicio` (date) |
| `chunks` | 46 | `trusted/chunks/` | `doc_id`, `secao` e `texto` (string), `status` (string, coluna de partição) |

Partições de `chunks`: `status=vigente` (43 linhas) e `status=revogada` (3 linhas).

### Consulta 1: seções vigentes por área (junta as duas tabelas)

```sql
-- Quantos documentos e seções vigentes cada área mantém? (junta as duas tabelas)
SELECT d.area_responsavel,
       COUNT(DISTINCT d.doc_id) AS documentos,
       COUNT(*) AS secoes
FROM documentos d
JOIN chunks c ON c.doc_id = d.doc_id
WHERE c.status = 'vigente'
GROUP BY d.area_responsavel
ORDER BY secoes DESC, d.area_responsavel;
```

| area_responsavel | documentos | secoes |
| --- | --- | --- |
| Pessoas e Cultura | 8 | 31 |
| Compliance | 1 | 4 |
| Financeiro | 1 | 4 |
| Segurança da Informação | 1 | 4 |

Dados varridos: 464 bytes

### Consulta 2: trabalho remoto (junta as duas tabelas)

```sql
-- O que cada documento diz sobre trabalho remoto, e ele ainda vale? (junta as duas tabelas)
SELECT d.doc_id, d.versao, c.status, c.secao, c.texto
FROM documentos d
JOIN chunks c ON c.doc_id = d.doc_id
WHERE LOWER(c.texto) LIKE '%remot%'
ORDER BY c.status DESC, d.doc_id, c.secao;
```

| doc_id | versao | status | secao | texto |
| --- | --- | --- | --- | --- |
| FAQ-001 | 1.2 | vigente | Posso trabalhar remoto todos os dias? | Não. A regra vigente permite até 3 dias remotos por semana. Veja a POL-005. |
| POL-003 | 4.0 | vigente | Auxílio para trabalho remoto | O auxílio para trabalho remoto segue a regra da política de trabalho híbrido vigente. Consulte a POL-005. |
| POL-005 | 2.0 | vigente | Auxílio para trabalho remoto | O auxílio para trabalho remoto é de 120 reais por mês. O valor é pago junto com o salário e não depende do número de dias remotos. |
| POL-005 | 2.0 | vigente | Regra de trabalho remoto | O colaborador pode trabalhar de forma remota em até 3 dias por semana. Os dias presenciais obrigatórios são terça-feira e quinta-feira. |
| POL-004 | 1.0 | revogada | Auxílio | Não há auxílio financeiro para trabalho remoto nesta versão da política. |
| POL-004 | 1.0 | revogada | Regra de trabalho remoto | O colaborador pode trabalhar de forma remota em até 2 dias por semana. Os dias remotos são combinados com o gestor direto. |

Dados varridos: 6138 bytes

O resultado mostra o conflito entre a `POL-004` (revogada, 2 dias por semana) e a `POL-005` (vigente, 3 dias por semana).

### Consulta 3: seções por documento

```sql
-- Quantas seções cada documento tem?
SELECT doc_id, status, COUNT(*) AS secoes
FROM chunks
GROUP BY doc_id, status
ORDER BY doc_id;
```

| doc_id | status | secoes |
| --- | --- | --- |
| FAQ-001 | vigente | 6 |
| POL-001 | vigente | 3 |
| POL-002 | vigente | 4 |
| POL-003 | vigente | 4 |
| POL-004 | revogada | 3 |
| POL-005 | vigente | 3 |
| POL-006 | vigente | 4 |
| POL-007 | vigente | 4 |
| POL-008 | vigente | 4 |
| POL-009 | vigente | 4 |
| POL-010 | vigente | 3 |
| POL-011 | vigente | 4 |

Dados varridos: 228 bytes

### Efeito da partição

Sem o filtro:

```sql
-- Mesma consulta do arquivo 05, sem o filtro de partição
SELECT COUNT(*) AS secoes, SUM(LENGTH(texto)) AS caracteres
FROM chunks;
```

| secoes | caracteres |
| --- | --- |
| 46 | 5655 |

Dados varridos: 4652 bytes

Com o filtro:

```sql
-- Mesma consulta do arquivo 04, com o filtro de partição
SELECT COUNT(*) AS secoes, SUM(LENGTH(texto)) AS caracteres
FROM chunks
WHERE status = 'vigente';
```

| secoes | caracteres |
| --- | --- |
| 43 | 5353 |

Dados varridos: 4057 bytes

| Consulta | Dados varridos |
| --- | --- |
| Sem o filtro de partição | 4652 bytes |
| Com o filtro `status = 'vigente'` | 4057 bytes |
| Diferença | 595 bytes a menos (12,8%) |

Por que particionar por `status`: o assistente só pode responder com documentos vigentes, então o filtro por `status` é o mais frequente. Com a partição, o Athena não lê os arquivos dos documentos revogados.

A redução é pequena porque só 3 das 46 seções são revogadas. Neste volume, ela também não muda o custo, já que o Athena cobra no mínimo 10 MB por consulta. O ganho cresceria com o acúmulo de versões revogadas.

## Parte 3: qualidade e reconciliação

As verificações são feitas por `src/verificar_qualidade.py`, que lê as zonas `raw` e `trusted` direto do bucket.

### Verificações de qualidade

| tabela | verificação | resultado | detalhe |
| --- | --- | --- | --- |
| documentos | contagem | aprovado | 12 linhas, esperado 12 |
| documentos | valores nulos | aprovado | 0 linhas com valor nulo ou vazio |
| documentos | duplicidade | aprovado | 0 chaves repetidas |
| documentos | schema | aprovado | 7 colunas e tipos comparados |
| chunks | contagem | aprovado | 46 linhas, esperado 46 |
| chunks | valores nulos | aprovado | 0 linhas com valor nulo ou vazio |
| chunks | duplicidade | aprovado | 0 chaves repetidas |
| chunks | schema | aprovado | 4 colunas e tipos comparados |

A chave usada na duplicidade é `doc_id` em `documentos`, e `doc_id` com `secao` em `chunks`. No schema, o script compara o nome e o tipo de cada coluna.

### Reconciliação `raw` x `trusted`

As seções de `raw` foram contadas direto nos documentos, sem usar as tabelas.

| doc_id | status | seções em raw | linhas em trusted | diferença |
| --- | --- | --- | --- | --- |
| FAQ-001 | vigente | 6 | 6 | 0 |
| POL-001 | vigente | 3 | 3 | 0 |
| POL-002 | vigente | 4 | 4 | 0 |
| POL-003 | vigente | 4 | 4 | 0 |
| POL-004 | revogada | 3 | 3 | 0 |
| POL-005 | vigente | 3 | 3 | 0 |
| POL-006 | vigente | 4 | 4 | 0 |
| POL-007 | vigente | 4 | 4 | 0 |
| POL-008 | vigente | 4 | 4 | 0 |
| POL-009 | vigente | 4 | 4 | 0 |
| POL-010 | vigente | 3 | 3 | 0 |
| POL-011 | vigente | 4 | 4 | 0 |
| Total | | 46 | 46 | 0 |

Explicação das contagens:

- **13 arquivos em `raw` e 12 linhas em `documentos`:** o arquivo a mais é o `metadados.csv`. Ele dá origem à tabela, mas não é um documento.
- **12 documentos e 46 linhas em `chunks`:** cada linha é uma seção, e cada documento tem de 3 a 6 seções. O cabeçalho dos documentos não é uma seção, por isso não vira linha.
- **46 seções no total e 43 vigentes:** as outras 3 são da `POL-004`, que está revogada. Elas continuam na tabela, na partição `status=revogada`.
- **Diferença entre `raw` e `trusted`:** zero em todos os documentos. Nenhuma seção foi perdida ou duplicada.

### Falha simulada e tratamento

Os dados reais passaram em todas as verificações. Para testar se o script detecta problemas, foi feita uma simulação com `--simular-falha`. Ela usa uma cópia dos dados em memória e não altera o bucket. Foram adicionadas uma linha repetida e uma linha com texto nulo.

Falha detectada:

| tabela | verificação | resultado | detalhe |
| --- | --- | --- | --- |
| chunks | contagem | reprovado | 48 linhas, esperado 46 |
| chunks | valores nulos | reprovado | 1 linhas com valor nulo ou vazio |
| chunks | duplicidade | reprovado | 1 chaves repetidas |
| chunks | schema | aprovado | 4 colunas e tipos comparados |

Tratamento aplicado:

- Linha repetida: removida, mantendo a primeira ocorrência.
- Linha com texto nulo (`POL-999`, seção `Teste`): separada em quarentena, fora da tabela.

Resultado depois do tratamento:

| tabela | verificação | resultado | detalhe |
| --- | --- | --- | --- |
| chunks | contagem | aprovado | 46 linhas, esperado 46 |
| chunks | valores nulos | aprovado | 0 linhas com valor nulo ou vazio |
| chunks | duplicidade | aprovado | 0 chaves repetidas |
| chunks | schema | aprovado | 4 colunas e tipos comparados |

## Parte 4: assistente no Bedrock

### O que mudou

- `src/assistente/carregar_corpus.py`: lê o corpus e o `metadados.csv` da zona `raw` do bucket.
- `src/assistente/resposta.py`: a função `responder()` gera a resposta com o modelo `amazon.nova-lite-v1:0`, a partir do chunk recuperado. A versão do Bootcamp foi mantida como `responder_extrativo()`.
- `src/assistente/recuperacao.py`: não foi alterado. A função `buscar()` é a mesma do Bootcamp e deixa a `POL-004` fora do ranqueamento.
- Threshold: mantido em 0,30. Abaixo dele, o modelo não é chamado.

A comparação foi feita com `src/assistente/comparar.py`.

### Tabela comparativa

As duas versões têm o mesmo `STATUS`, a mesma `FONTE` e o mesmo `SCORE` em todas as perguntas.

| Pergunta | Gerada fiel ao documento | O que a versão gerada deixou de fora | Tokens de entrada / saída | Custo (US$) | Latência extrativa (ms) | Latência gerada (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| P01 | sim | o portal onde se faz o pedido e o prazo do gestor | 166 / 17 | 0,0000140 | 3 | 919 |
| P02 | sim | os dias presenciais obrigatórios | 148 / 15 | 0,0000125 | 2 | 488 |
| P03 | sim | a data do crédito | 149 / 20 | 0,0000137 | 2 | 477 |
| P04 | sim | o aviso de que notas fora do prazo não são reembolsadas | 159 / 29 | 0,0000165 | 2 | 625 |
| P05 | sim | a exigência de letras, números e símbolos e a troca a cada 180 dias | 153 / 14 | 0,0000125 | 2 | 489 |
| P06 | sim | a informação de que são duas vezes por ano | 133 / 13 | 0,0000111 | 42 | 668 |
| P07 | sim | os outros equipamentos e o agendamento com o time de TI | 159 / 19 | 0,0000141 | 2 | 443 |
| P08 | sim | os outros dados proibidos e como pedir a aprovação | 176 / 34 | 0,0000187 | 2 | 528 |
| P09 | sim | a regra de que o saldo não passa para o ano seguinte | 148 / 18 | 0,0000132 | 2 | 467 |
| P10 | não se aplica | nada, mesma mensagem padrão | modelo não chamado | 0,0000000 | 2 | 2 |

- **Fidelidade:** as 9 respostas geradas estão de acordo com o trecho da fonte e com o gabarito. Nenhuma trouxe um número que não esteja no trecho.
- **Diferença principal:** a versão gerada é mais direta, mas omite informações do trecho. Na `P04`, por exemplo, ela informa o prazo, mas não avisa que notas fora do prazo não são reembolsadas.
- **Custo:** US$ 0,000126 no total, cerca de US$ 0,000014 por pergunta respondida. Foi calculado com os tokens de cada chamada e o preço do modelo em `us-east-2`: US$ 0,06 por milhão de tokens de entrada e US$ 0,24 por milhão de saída. A versão extrativa não usa o modelo.
- **Latência:** a versão gerada levou em média 567 ms, de 443 a 919 ms, sem contar a `P10`. A extrativa levou cerca de 2 ms.
- **P10:** continua com `STATUS nao_encontrado` na versão gerada. O score foi 0,27, abaixo do threshold, e o modelo não foi chamado.

### Saída das 10 perguntas

#### P01

Versão extrativa:

```text
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: A solicitação é feita no portal de Pessoas e Cultura com antecedência mínima de 30 dias em relação ao início das férias. O gestor direto aprova ou recusa em até 5 dias úteis.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Com quantos dias de antecedência devo solicitar minhas férias?
RESPOSTA: Você deve solicitar suas férias com antecedência mínima de 30 dias.
FONTE: POL-002 | Política de Férias | Seção: Como solicitar
SCORE: 0.41
STATUS: encontrado
```

#### P02

Versão extrativa:

```text
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: O colaborador pode trabalhar de forma remota em até 3 dias por semana. Os dias presenciais obrigatórios são terça-feira e quinta-feira.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Quantos dias por semana posso trabalhar de forma remota?
RESPOSTA: Você pode trabalhar de forma remota em até 3 dias por semana.
FONTE: POL-005 | Política de Trabalho Híbrido (versão 2) | Seção: Regra de trabalho remoto
SCORE: 0.53
STATUS: encontrado
```

#### P03

Versão extrativa:

```text
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O valor do vale-refeição é de 40 reais por dia útil trabalhado. O crédito é feito no primeiro dia útil de cada mês.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Qual é o valor do vale-refeição por dia?
RESPOSTA: O valor do vale-refeição é de 40 reais por dia útil trabalhado.
FONTE: POL-003 | Política de Benefícios | Seção: Vale-refeição
SCORE: 0.56
STATUS: encontrado
```

#### P04

Versão extrativa:

```text
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: A nota fiscal deve ser enviada no portal Financeiro em até 15 dias corridos após a data da despesa. Notas enviadas fora do prazo não são reembolsadas.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Qual é o prazo para enviar uma nota fiscal de reembolso?
RESPOSTA: O prazo para enviar uma nota fiscal de reembolso é de até 15 dias corridos após a data da despesa.
FONTE: POL-006 | Política de Reembolso de Despesas | Seção: Prazo para envio
SCORE: 0.31
STATUS: encontrado
```

#### P05

Versão extrativa:

```text
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: As senhas devem ter no mínimo 12 caracteres, com letras, números e símbolos. A troca de senha é obrigatória a cada 180 dias.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Qual é o tamanho mínimo da senha corporativa?
RESPOSTA: As senhas devem ter no mínimo 12 caracteres.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Senhas
SCORE: 0.33
STATUS: encontrado
```

#### P06

Versão extrativa:

```text
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre duas vezes por ano, nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.50
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Em quais meses acontece a avaliação de desempenho?
RESPOSTA: A avaliação de desempenho ocorre nos meses de junho e dezembro.
FONTE: POL-007 | Política de Avaliação de Desempenho | Seção: Ciclo
SCORE: 0.50
STATUS: encontrado
```

#### P07

Versão extrativa:

```text
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: O colaborador deve devolver notebook, monitor, cadeira e crachá em até 5 dias úteis após o último dia de trabalho. A devolução é agendada com o time de TI.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Em quantos dias devo devolver o notebook após o desligamento?
RESPOSTA: Você deve devolver o notebook em até 5 dias úteis após o último dia de trabalho.
FONTE: POL-008 | Política de Desligamento | Seção: Devolução de equipamentos
SCORE: 0.39
STATUS: encontrado
```

#### P08

Versão extrativa:

```text
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: É proibido inserir dados de clientes, dados pessoais ou código-fonte proprietário em ferramentas de inteligência artificial externas sem aprovação prévia da área de Segurança da Informação. O pedido de aprovação é feito por chamado no portal de TI.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Posso colocar dados de clientes em uma ferramenta de inteligência artificial externa?
RESPOSTA: Não, é proibido inserir dados de clientes em ferramentas de inteligência artificial externas sem aprovação prévia da área de Segurança da Informação.
FONTE: POL-009 | Política de Segurança da Informação | Seção: Uso de ferramentas de inteligência artificial externas
SCORE: 0.47
STATUS: encontrado
```

#### P09

Versão extrativa:

```text
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: Cada colaborador tem um orçamento anual de 2000 reais para treinamentos. O saldo não utilizado não é transferido para o ano seguinte.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado
```

Versão gerada:

```text
PERGUNTA: Qual é o orçamento anual de treinamento por colaborador?
RESPOSTA: Cada colaborador tem um orçamento anual de 2000 reais para treinamentos.
FONTE: POL-010 | Política de Treinamento e Desenvolvimento | Seção: Orçamento
SCORE: 0.32
STATUS: encontrado
```

#### P10

Versão extrativa:

```text
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes. Procure a área de Pessoas e Cultura.
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```

Versão gerada:

```text
PERGUNTA: Qual é a política de estacionamento da empresa?
RESPOSTA: Não encontrei essa informação nas políticas vigentes. Procure a área de Pessoas e Cultura.
FONTE: nenhuma
SCORE: 0.27
STATUS: nao_encontrado
```

## Parte 5: custo e operação

### Estimativa de custo mensal

Estimativa no AWS Pricing Calculator, feita em 29/12/2026: https://calculator.aws/#/estimate?id=dbb6ab2baf04cb4d6bfea1201826e57ad4a6dc5d

Região: US East (Ohio), `us-east-2`. O S3 ficou sem configuração na calculadora, e o Bedrock não foi incluído. Os dois foram calculados à parte, com os preços oficiais da AWS para a região.

| Serviço | Premissa de uso por mês | Custo mensal (US$) | Origem |
| --- | --- | --- | --- |
| AWS Lambda | 1.000 execuções de 500 ms com 256 MB, sem o nível gratuito | 0,00 | calculadora |
| Amazon Athena | 200 consultas, com 10 MB cobrados em cada uma | 0,01 | calculadora |
| Amazon CloudWatch | 0,1 GB de logs recebidos | 0,05 | calculadora |
| Amazon S3 | 1 GB guardado, 5.000 PUT e 50.000 GET | 0,07 | cálculo à parte |
| Amazon Bedrock (Nova Lite) | 3.000 perguntas, com 155 tokens de entrada e 20 de saída em cada uma | 0,04 | cálculo à parte |
| Total | | 0,17 | 0,06 da calculadora e 0,11 do cálculo à parte |

- **Tokens por pergunta:** são a média medida na Parte 4. As outras quantidades são suposições para uma empresa pequena, com cerca de 100 perguntas por dia.
- **Lambda:** o custo é de cerca de US$ 0,002, que a calculadora arredonda para zero.
- **S3:** 1 GB x US$ 0,023, mais 5.000 PUT x US$ 0,005 por mil, mais 50.000 GET x US$ 0,0004 por mil.
- **Bedrock:** 465.000 tokens de entrada x US$ 0,06 por milhão, mais 60.000 de saída x US$ 0,24 por milhão.
- **Glue Data Catalog:** não entrou na conta, porque duas tabelas ficam dentro do nível gratuito.
- **Limite do programa:** a estimativa fica bem abaixo dos US$ 5 por mês.

### Onde ficam os logs

| Componente | Localização |
| --- | --- |
| Lambda | CloudWatch Logs, no grupo `/aws/lambda/horizonte-tech-ingestao-raw`, com retenção de 14 dias |
| S3 | Cada arquivo que chega em `raw/` aparece no log da Lambda. As mudanças de configuração do bucket ficam no CloudTrail |
| Athena | Histórico de consultas, no console do Athena |
| Glue Data Catalog | CloudTrail, com a criação do banco e das tabelas. Não há log de crawler, porque nenhum foi usado |
| Bedrock | CloudTrail, com o registro das chamadas. O texto das perguntas e respostas não é gravado, porque esse log não está ativado |
| Scripts locais | Saída no terminal, registrada neste arquivo |

### Recursos removidos

| Recurso | Motivo |
| --- | --- |
| `trusted/ingestao/teste.txt` | Arquivo do teste de acesso negado da Parte 0 |
| 14 arquivos em `refined/athena/` | Resultados temporários das consultas, já registrados neste arquivo |

O grupo de logs da Lambda não tinha prazo de retenção. Ele passou a guardar os logs por 14 dias, para não acumular custo.

Continuam ativos, para a correção do desafio: o bucket com as três zonas, a Lambda com o evento e o papel, o grupo de logs, e o banco `horizonte_tech` com as duas tabelas. Nenhum deles cobra por hora: o custo vem do armazenamento e do uso.
