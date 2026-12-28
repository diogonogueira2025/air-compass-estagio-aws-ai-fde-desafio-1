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
