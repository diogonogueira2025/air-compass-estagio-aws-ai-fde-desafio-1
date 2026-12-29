"""Executa no Athena os comandos de um ou mais arquivos .sql.

Uso: python src/consultar.py sql/arquivo.sql [outro.sql ...]
"""

import sys
import time
from pathlib import Path

import boto3

BANCO = "horizonte_tech"
RESULTADOS = "s3://horizonte-tech-datalake-diogo-sep26/refined/athena/"
athena = boto3.Session(profile_name="desafio").client("athena")


def executar(sql):
    consulta_id = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": BANCO},
        ResultConfiguration={"OutputLocation": RESULTADOS},
    )["QueryExecutionId"]
    while True:
        execucao = athena.get_query_execution(QueryExecutionId=consulta_id)["QueryExecution"]
        estado = execucao["Status"]["State"]
        if estado == "SUCCEEDED":
            return execucao
        if estado in ("FAILED", "CANCELLED"):
            sys.exit(f"{estado}: {execucao['Status'].get('StateChangeReason')}")
        time.sleep(1)


def mostrar_resultado(consulta_id):
    linhas = athena.get_query_results(QueryExecutionId=consulta_id)["ResultSet"]["Rows"]
    for numero, linha in enumerate(linhas):
        valores = [celula.get("VarCharValue", "") for celula in linha["Data"]]
        print("| " + " | ".join(valores) + " |")
        if numero == 0:
            print("| " + " | ".join("---" for _ in valores) + " |")


for caminho in sys.argv[1:]:
    print(f"\n== {caminho}")
    for sql in Path(caminho).read_text(encoding="utf-8").split(";"):
        if not sql.strip():
            continue
        execucao = executar(sql.strip())
        if execucao["StatementType"] == "DML":
            mostrar_resultado(execucao["QueryExecutionId"])
            print("\ndados varridos:", execucao["Statistics"]["DataScannedInBytes"], "bytes")
        else:
            print("ok:", sql.strip().splitlines()[0])
