import json

import boto3
from botocore.exceptions import ClientError

BUCKET = "horizonte-tech-datalake-diogo-sep26"
s3 = boto3.client("s3")


def testar(nome, funcao, **parametros):
    try:
        funcao(Bucket=BUCKET, **parametros)
        return {"acao": nome, "chave": parametros["Key"], "resultado": "PERMITIDO"}
    except ClientError as erro:
        return {
            "acao": nome,
            "chave": parametros["Key"],
            "resultado": "NEGADO",
            "codigo": erro.response["Error"]["Code"],
            "mensagem": erro.response["Error"]["Message"],
        }


def lambda_handler(event, context):
    resultados = [
        testar("s3:PutObject", s3.put_object, Key="trusted/ingestao/teste.txt", Body=b"teste"),
        testar("s3:PutObject", s3.put_object, Key="refined/teste.txt", Body=b"teste"),
        testar("s3:DeleteObject", s3.delete_object, Key="raw/teste.txt"),
    ]
    print(json.dumps(resultados, ensure_ascii=False))
    return resultados