# Saídas e Evidências — Desafio 1: Do dado ao assistente na nuvem

## Parte 0: Setup

### Bucket S3 e prefixos das zonas do Data Lake
- **Região:** `us-east-2`
- **Bucket:** `horizonte-tech-datalake-diogo`
- **Prefixos criados:**
  - `raw/` (zona de dados originais)
  - `trusted/` (zona de dados validados e controle de ingestão)
  - `refined/` (zona de dados prontos para consumo)

### Role e política IAM mínima da função Lambda
- **Função Lambda:** `horizonte-tech-ingestao-raw`
- **Role IAM:** `horizonte-tech-lambda-ingestao-role`
- **Arquivo da política no repositório:** `infra/iam_policy_lambda.json`

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "LerObjetosZonaRaw",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject"
      ],
      "Resource": "arn:aws:s3:::horizonte-tech-datalake-diogo/raw/*"
    },
    {
      "Sid": "RegistrarMetadadosIdempotentesEmTrusted",
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::horizonte-tech-datalake-diogo/trusted/ingestao/*"
    },
    {
      "Sid": "GravarLogsDaPropriaLambda",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": [
        "arn:aws:logs:us-east-2:777772035083:log-group:/aws/lambda/horizonte-tech-ingestao-raw",
        "arn:aws:logs:us-east-2:777772035083:log-group:/aws/lambda/horizonte-tech-ingestao-raw:*"
      ]
    }
  ]
}
```

### Justificativa de cada permissão

| Ação | Recurso | Justificativa |
| --- | --- | --- |
| `s3:GetObject` | `arn:aws:s3:::horizonte-tech-datalake-diogo/raw/*` | Necessária para a Lambda consultar metadados (`HeadObject`) e ler os objetos recebidos na zona `raw`. |
| `s3:GetObject` | `arn:aws:s3:::horizonte-tech-datalake-diogo/trusted/ingestao/*` | Necessária para verificar se um arquivo com a mesma chave e `ETag` já foi processado, garantindo idempotência no reenvio. |
| `s3:PutObject` | `arn:aws:s3:::horizonte-tech-datalake-diogo/trusted/ingestao/*` | Necessária para gravar o registro de metadados da ingestão na área controlada de `trusted/ingestao/`, sem permitir escrita em `raw/` nem em `refined/`. |
| `logs:CreateLogGroup` | `/aws/lambda/horizonte-tech-ingestao-raw` | Necessária para criar o grupo de logs exclusivo da própria função Lambda no CloudWatch, sem conceder permissão sobre todos os grupos (`*`). |
| `logs:CreateLogStream` | `/aws/lambda/horizonte-tech-ingestao-raw:*` | Necessária para criar streams de log a cada execução da função Lambda. |
| `logs:PutLogEvents` | `/aws/lambda/horizonte-tech-ingestao-raw:*` | Necessária para gravar os registros de execução e metadados dos arquivos no CloudWatch Logs. |

Permissões explicitamente omitidas por menor privilégio: `s3:DeleteObject`, `s3:PutObject` em `raw/*` (evita alteração de dado bruto e loop de disparo do evento S3), qualquer acesso a `refined/*`, `s3:ListAllMyBuckets` e wildcards amplos (`s3:*` ou `Resource: "*"`).

### Teste de acesso negado
- **Evento de teste:** `teste-acesso-negado`
- **Request ID:** `e7833052-f524-4865-a271-33a545b9fa3f`
- **Identidade assumida:** `arn:aws:sts::777772035083:assumed-role/horizonte-tech-lambda-ingestao-role/horizonte-tech-ingestao-raw`
- **Status da execução:** `Succeeded` (erros `ClientError` capturados e registrados)

```json
{
  "identidade_role": "arn:aws:sts::777772035083:assumed-role/horizonte-tech-lambda-ingestao-role/horizonte-tech-ingestao-raw",
  "testes_acesso_negado": [
    {
      "acao": "s3:PutObject",
      "recurso": "s3://horizonte-tech-datalake-diogo/refined/teste_acesso_negado.txt",
      "resultado": "ACESSO_NEGADO",
      "codigo_erro": "AccessDenied",
      "mensagem": "User: arn:aws:sts::777772035083:assumed-role/horizonte-tech-lambda-ingestao-role/horizonte-tech-ingestao-raw is not authorized to perform: s3:PutObject on resource: \"arn:aws:s3:::horizonte-tech-datalake-diogo/refined/teste_acesso_negado.txt\" because no identity-based policy allows the s3:PutObject action",
      "http_status": 403
    },
    {
      "acao": "s3:DeleteObject",
      "recurso": "s3://horizonte-tech-datalake-diogo/raw/teste_acesso_negado.txt",
      "resultado": "ACESSO_NEGADO",
      "codigo_erro": "AccessDenied",
      "mensagem": "User: arn:aws:sts::777772035083:assumed-role/horizonte-tech-lambda-ingestao-role/horizonte-tech-ingestao-raw is not authorized to perform: s3:DeleteObject on resource: \"arn:aws:s3:::horizonte-tech-datalake-diogo/raw/teste_acesso_negado.txt\" because no identity-based policy allows the s3:DeleteObject action",
      "http_status": 403
    }
  ]
}
```
