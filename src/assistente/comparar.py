"""Roda as 10 perguntas nas versões extrativa e gerada e compara as duas."""

import re
import time

import pandas as pd

from carregar_corpus import PASTA_INSUMOS
from resposta import MODELO, cliente_bedrock, responder_com_uso, responder_extrativo

# Preço do Nova Lite em us-east-2, em dólares por token.
PRECO_ENTRADA = 0.06 / 1_000_000
PRECO_SAIDA = 0.24 / 1_000_000


def medir(funcao, pergunta: str):
    """Executa a função e retorna o resultado e o tempo em milissegundos."""
    inicio = time.perf_counter()
    resultado = funcao(pergunta)
    return resultado, (time.perf_counter() - inicio) * 1000


def campo(saida: str, nome: str) -> str:
    """Extrai um campo do modelo de saída acessível."""
    return re.search(rf"^{nome}: (.*)$", saida, re.MULTILINE)[1]


def calcular_custo(uso: dict[str, int] | None) -> float:
    if uso is None:
        return 0.0
    return uso["inputTokens"] * PRECO_ENTRADA + uso["outputTokens"] * PRECO_SAIDA


def numeros_novos(gerada: str, extrativa: str) -> str:
    """Lista números da resposta gerada que não existem no trecho da fonte."""
    novos = set(re.findall(r"\d+", gerada)) - set(re.findall(r"\d+", extrativa))
    return ", ".join(sorted(novos)) or "nenhum"


if __name__ == "__main__":
    # Carrega o corpus e cria o cliente antes, para não contar na latência.
    responder_extrativo("aquecimento")
    cliente_bedrock()
    perguntas_df = pd.read_csv(PASTA_INSUMOS / "perguntas_gabarito.csv")
    linhas, custo_total = [], 0.0

    for _, item in perguntas_df.iterrows():
        pergunta = item["pergunta"]
        extrativa, ms_extrativa = medir(responder_extrativo, pergunta)
        (gerada, uso), ms_gerada = medir(responder_com_uso, pergunta)
        custo = calcular_custo(uso)
        custo_total += custo

        print(f"### {item['pergunta_id']}\n")
        print(f"Versão extrativa:\n\n```text\n{extrativa}\n```\n")
        print(f"Versão gerada:\n\n```text\n{gerada}\n```\n")
        tokens = f"{uso['inputTokens']} / {uso['outputTokens']}" if uso else "modelo não chamado"
        linhas.append(
            f"| {item['pergunta_id']} | {campo(extrativa, 'STATUS')} | {campo(gerada, 'STATUS')} "
            f"| {numeros_novos(campo(gerada, 'RESPOSTA'), campo(extrativa, 'RESPOSTA'))} "
            f"| {tokens} | {custo:.7f} | {ms_extrativa:.0f} | {ms_gerada:.0f} |"
        )

    print("### Medições\n")
    print("| pergunta | STATUS extrativa | STATUS gerada | números fora do trecho "
          "| tokens entrada / saída | custo (US$) | latência extrativa (ms) | latência gerada (ms) |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    print("\n".join(linhas))
    print(f"\nModelo: {MODELO}. Custo total: US$ {custo_total:.6f}")
