import json
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError

s3 = boto3.client("s3")


def registrar(bucket, chave):
    cabecalho = s3.head_object(Bucket=bucket, Key=chave)
    etag = cabecalho["ETag"].strip('"')
    registro = {
        "arquivo": chave,
        "tamanho_bytes": cabecalho["ContentLength"],
        "recebido_em": cabecalho["LastModified"].isoformat(),
        "etag": etag,
    }
    destino = f"trusted/ingestao/{chave.removeprefix('raw/')}/{etag}.json"

    try:
        s3.put_object(
            Bucket=bucket,
            Key=destino,
            Body=json.dumps(registro, ensure_ascii=False).encode("utf-8"),
            ContentType="application/json",
            IfNoneMatch="*",
        )
        situacao = "registrado"
    except ClientError as erro:
        if erro.response["Error"]["Code"] != "PreconditionFailed":
            raise
        situacao = "ja_registrado"

    print(json.dumps({"situacao": situacao, **registro}, ensure_ascii=False))
    return situacao


def lambda_handler(event, context):
    situacoes = []
    for item in event["Records"]:
        bucket = item["s3"]["bucket"]["name"]
        chave = unquote_plus(item["s3"]["object"]["key"])
        if chave.endswith("/"):
            continue
        situacoes.append(registrar(bucket, chave))
    return situacoes