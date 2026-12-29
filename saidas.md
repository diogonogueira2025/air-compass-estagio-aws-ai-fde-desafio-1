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
