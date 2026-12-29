import csv
import io
from collections import Counter
from datetime import date

import boto3
import pyarrow as pa
import pyarrow.parquet as pq

BUCKET = "horizonte-tech-datalake-diogo-sep26"
s3 = boto3.Session(profile_name="desafio").client("s3")


def ler_texto(chave):
    objeto = s3.get_object(Bucket=BUCKET, Key=chave)
    return objeto["Body"].read().decode("utf-8")


def montar_documentos():
    linhas = csv.DictReader(io.StringIO(ler_texto("raw/metadados.csv")))
    return [
        {**linha, "vigencia_inicio": date.fromisoformat(linha["vigencia_inicio"])}
        for linha in linhas
    ]


def separar_secoes(markdown):
    secoes = []
    for bloco in markdown.split("\n## ")[1:]:
        titulo, _, texto = bloco.partition("\n")
        secoes.append((titulo.strip(), texto.strip()))
    return secoes


def montar_chunks(documentos):
    chunks = []
    for documento in documentos:
        markdown = ler_texto(f"raw/corpus/{documento['arquivo']}")
        for secao, texto in separar_secoes(markdown):
            chunks.append(
                {
                    "doc_id": documento["doc_id"],
                    "secao": secao,
                    "texto": texto,
                    "status": documento["status"],
                }
            )
    return chunks


def gravar_parquet(linhas, chave):
    arquivo = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(linhas), arquivo)
    s3.put_object(Bucket=BUCKET, Key=chave, Body=arquivo.getvalue())
    print("gravado:", chave, f"({len(linhas)} linhas)")


def gravar_tabelas(documentos, chunks):
    gravar_parquet(documentos, "trusted/documentos/documentos.parquet")
    # O status fica no nome da pasta (partição), e não dentro do arquivo.
    for status in sorted({chunk["status"] for chunk in chunks}):
        linhas = [
            {coluna: valor for coluna, valor in chunk.items() if coluna != "status"}
            for chunk in chunks
            if chunk["status"] == status
        ]
        gravar_parquet(linhas, f"trusted/chunks/status={status}/chunks.parquet")


if __name__ == "__main__":
    documentos = montar_documentos()
    chunks = montar_chunks(documentos)
    print("documentos:", len(documentos))
    print("chunks:", len(chunks))
    print("chunks por status:", dict(Counter(chunk["status"] for chunk in chunks)))
    gravar_tabelas(documentos, chunks)
