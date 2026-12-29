"""Verifica a qualidade da zona trusted e a compara com a zona raw.

Uso:
  python src/verificar_qualidade.py                  verifica os dados reais
  python src/verificar_qualidade.py --simular-falha  provoca uma falha em memória
"""

import io
import sys
from collections import Counter

import pyarrow.parquet as pq

from montar_tabelas import BUCKET, ler_texto, s3

ESQUEMAS = {
    "documentos": {
        "doc_id": "string",
        "titulo": "string",
        "area_responsavel": "string",
        "vigencia_inicio": "date32[day]",
        "versao": "string",
        "status": "string",
        "arquivo": "string",
    },
    "chunks": {"doc_id": "string", "secao": "string", "texto": "string", "status": "string"},
}
CHAVES = {"documentos": ["doc_id"], "chunks": ["doc_id", "secao"]}


def listar(prefixo):
    objetos = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefixo).get("Contents", [])
    return [objeto["Key"] for objeto in objetos if not objeto["Key"].endswith("/")]


def ler_tabela(nome):
    """Lê os arquivos Parquet da tabela e devolve as linhas e o esquema de cada arquivo."""
    linhas, esquemas = [], []
    for chave in listar(f"trusted/{nome}/"):
        corpo = s3.get_object(Bucket=BUCKET, Key=chave)["Body"].read()
        tabela = pq.read_table(io.BytesIO(corpo))
        esquema = {campo.name: str(campo.type) for campo in tabela.schema}
        particao = {}
        if "/status=" in chave:
            particao = {"status": chave.split("/status=")[1].split("/")[0]}
            esquema["status"] = "string"
        linhas += [{**linha, **particao} for linha in tabela.to_pylist()]
        esquemas.append(esquema)
    return linhas, esquemas


def contar_raw():
    """Conta as seções de cada documento direto na zona raw, sem usar o metadados.csv."""
    secoes = {}
    for chave in listar("raw/corpus/"):
        doc_id = chave.split("/")[-1].split("_")[0]
        secoes[doc_id] = sum(
            linha.startswith("## ") for linha in ler_texto(chave).splitlines()
        )
    return secoes


def linhas_com_nulo(linhas):
    return [linha for linha in linhas if any(valor in (None, "") for valor in linha.values())]


def chaves_repetidas(nome, linhas):
    contagem = Counter(tuple(linha[coluna] for coluna in CHAVES[nome]) for linha in linhas)
    return [chave for chave, vezes in contagem.items() if vezes > 1]


def verificar(nome, linhas, esquemas, esperado):
    nulos = linhas_com_nulo(linhas)
    repetidas = chaves_repetidas(nome, linhas)
    esquema_ok = bool(esquemas) and all(esquema == ESQUEMAS[nome] for esquema in esquemas)
    testes = [
        ("contagem", len(linhas) == esperado, f"{len(linhas)} linhas, esperado {esperado}"),
        ("valores nulos", not nulos, f"{len(nulos)} linhas com valor nulo ou vazio"),
        ("duplicidade", not repetidas, f"{len(repetidas)} chaves repetidas"),
        ("schema", esquema_ok, f"{len(ESQUEMAS[nome])} colunas e tipos comparados"),
    ]
    for teste, passou, detalhe in testes:
        print(f"| {nome} | {teste} | {'aprovado' if passou else 'reprovado'} | {detalhe} |")
    return all(passou for _, passou, _ in testes)


def cabecalho(*colunas):
    print("| " + " | ".join(colunas) + " |")
    print("| " + " | ".join("---" for _ in colunas) + " |")


def reconciliar(raw, documentos, chunks):
    secoes_trusted = Counter(chunk["doc_id"] for chunk in chunks)
    status = {documento["doc_id"]: documento["status"] for documento in documentos}
    print("\nReconciliação raw x trusted\n")
    cabecalho("doc_id", "status", "seções em raw", "linhas em trusted", "diferença")
    for doc_id in sorted(set(raw) | set(status) | set(secoes_trusted)):
        origem, destino = raw.get(doc_id, 0), secoes_trusted[doc_id]
        situacao = status.get(doc_id, "ausente")
        print(f"| {doc_id} | {situacao} | {origem} | {destino} | {destino - origem} |")
    total_raw = sum(raw.values())
    print(f"| Total | | {total_raw} | {len(chunks)} | {len(chunks) - total_raw} |")
    print(f"\nDocumentos: {len(raw)} em raw, {len(documentos)} em trusted")
    return set(raw) == set(status) and raw == dict(secoes_trusted)


def simular_falha(chunks, esquemas, esperado):
    """Adiciona linhas ruins a uma cópia em memória, detecta e trata. Não grava no S3."""
    ruins = chunks + [
        dict(chunks[0]),
        {"doc_id": "POL-999", "secao": "Teste", "texto": None, "status": "vigente"},
    ]
    print("\nSimulação: cópia em memória com 1 linha repetida e 1 linha com texto nulo\n")
    cabecalho("tabela", "verificação", "resultado", "detalhe")
    verificar("chunks", ruins, esquemas, esperado)

    quarentena = linhas_com_nulo(ruins)
    validas = {}
    for linha in ruins:
        if linha not in quarentena:
            validas.setdefault((linha["doc_id"], linha["secao"]), linha)
    repetidas = len(ruins) - len(quarentena) - len(validas)
    print(f"\nTratamento: {repetidas} linha repetida removida")
    print(f"Tratamento: {len(quarentena)} linha separada em quarentena: {quarentena}\n")
    cabecalho("tabela", "verificação", "resultado", "detalhe")
    return verificar("chunks", list(validas.values()), esquemas, esperado)


if __name__ == "__main__":
    raw = contar_raw()
    documentos, esquemas_documentos = ler_tabela("documentos")
    chunks, esquemas_chunks = ler_tabela("chunks")
    total_secoes = sum(raw.values())

    if "--simular-falha" in sys.argv:
        aprovado = simular_falha(chunks, esquemas_chunks, total_secoes)
    else:
        print("Verificações de qualidade\n")
        cabecalho("tabela", "verificação", "resultado", "detalhe")
        resultados = [
            verificar("documentos", documentos, esquemas_documentos, len(raw)),
            verificar("chunks", chunks, esquemas_chunks, total_secoes),
            reconciliar(raw, documentos, chunks),
        ]
        aprovado = all(resultados)
    print("\nResultado final:", "aprovado" if aprovado else "reprovado")
    sys.exit(0 if aprovado else 1)
