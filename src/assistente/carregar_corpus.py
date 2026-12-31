import io
from pathlib import Path

import boto3
import pandas as pd

BUCKET = "horizonte-tech-datalake-diogo-sep26"
SESSAO = boto3.Session(profile_name="desafio")

# Usada só para ler o perguntas_gabarito.csv. O corpus vem do bucket.
PASTA_INSUMOS = (
    Path(__file__).resolve().parents[2]
    / "insumos_Desafio_Bootcamp_SEP26"
)


def ler_do_bucket(s3, chave: str) -> str:
    """Lê um arquivo de texto UTF-8 do bucket."""
    return s3.get_object(Bucket=BUCKET, Key=chave)["Body"].read().decode("utf-8")


def carregar_metadados(s3) -> pd.DataFrame:
    """Lê os metadados dos documentos em um DataFrame."""
    return pd.read_csv(io.StringIO(ler_do_bucket(s3, "raw/metadados.csv")))


def carregar_textos(metadados_df: pd.DataFrame, s3) -> pd.DataFrame:
    """Adiciona os textos a uma cópia dos metadados."""
    textos = []

    for _, documento in metadados_df.iterrows():
        textos.append(ler_do_bucket(s3, f"raw/corpus/{documento['arquivo']}"))

    documentos_df = metadados_df.copy()
    documentos_df["texto"] = textos

    return documentos_df


def carregar_documentos() -> pd.DataFrame:
    """Carrega do bucket os metadados e os textos completos do corpus."""
    s3 = SESSAO.client("s3")
    return carregar_textos(carregar_metadados(s3), s3)


def gerar_evidencia(documentos_df: pd.DataFrame) -> pd.DataFrame:
    """Reúne status e número de palavras, com doc_id como índice."""
    evidencia_df = documentos_df.copy()
    evidencia_df["numero_palavras"] = evidencia_df["texto"].str.split().str.len()

    return evidencia_df[["doc_id", "status", "numero_palavras"]].set_index("doc_id")


if __name__ == "__main__":
    documentos_df = carregar_documentos()
    evidencia_df = gerar_evidencia(documentos_df)

    print(documentos_df["status"].value_counts())
    print(evidencia_df)
