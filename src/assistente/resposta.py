from functools import lru_cache

import pandas as pd

from carregar_corpus import PASTA_INSUMOS, SESSAO
from recuperacao import buscar

THRESHOLD = 0.30
MENSAGEM_NAO_ENCONTRADO = (
    "Não encontrei essa informação nas políticas vigentes. "
    "Procure a área de Pessoas e Cultura."
)

MODELO = "amazon.nova-lite-v1:0"
SEM_RESPOSTA = "NAO_ENCONTRADO"
INSTRUCOES = (
    "Você responde a perguntas de colaboradores da Horizonte Tech. "
    "Use somente o trecho da política fornecido, sem acrescentar nada que não esteja nele. "
    "Mantenha os números, prazos, valores e condições exatamente como no trecho. "
    "Responda em português, em uma ou duas frases, em texto puro, sem listas nem markdown. "
    f"Se o trecho não responder à pergunta, escreva apenas {SEM_RESPOSTA}."
)


def formatar_saida(
    pergunta: str, resposta: str, fonte: str, score: float, status: str
) -> str:
    """Monta os cinco campos do modelo de saída acessível."""
    return (
        f"PERGUNTA: {pergunta}\n"
        f"RESPOSTA: {resposta}\n"
        f"FONTE: {fonte}\n"
        f"SCORE: {score:.2f}\n"
        f"STATUS: {status}"
    )


def recuperar(pergunta: str) -> tuple[pd.Series | None, float]:
    """Retorna o melhor chunk e o score, ou None quando o score está abaixo do limiar."""
    resultados_df = buscar(pergunta, k=1)
    if resultados_df.empty:
        return None, 0.0

    melhor_chunk = resultados_df.iloc[0]
    score = float(melhor_chunk["score"])
    return (melhor_chunk if score >= THRESHOLD else None), score


def formatar_encontrado(pergunta: str, resposta: str, chunk: pd.Series, score: float) -> str:
    """Monta a saída com a fonte vinda da busca, e não do texto gerado."""
    fonte = f"{chunk['doc_id']} | {chunk['titulo']} | Seção: {chunk['secao']}"
    return formatar_saida(pergunta, resposta, fonte, score, "encontrado")


def formatar_nao_encontrado(pergunta: str, score: float) -> str:
    """Monta a saída padrão para perguntas sem resposta."""
    return formatar_saida(pergunta, MENSAGEM_NAO_ENCONTRADO, "nenhuma", score, "nao_encontrado")


def responder_extrativo(pergunta: str) -> str:
    """Versão do Bootcamp: retorna o texto do melhor chunk, sem usar o modelo."""
    chunk, score = recuperar(pergunta)
    if chunk is None:
        return formatar_nao_encontrado(pergunta, score)
    return formatar_encontrado(pergunta, chunk["texto"], chunk, score)


@lru_cache(maxsize=1)
def cliente_bedrock():
    """Cria o cliente do Bedrock uma vez e o reutiliza."""
    return SESSAO.client("bedrock-runtime")


def gerar_resposta(pergunta: str, trecho: str) -> tuple[str, dict[str, int]]:
    """Gera a resposta a partir do trecho e retorna também os tokens usados."""
    resultado = cliente_bedrock().converse(
        modelId=MODELO,
        system=[{"text": INSTRUCOES}],
        messages=[{
            "role": "user",
            "content": [{"text": f"Trecho da política:\n{trecho}\n\nPergunta: {pergunta}"}],
        }],
        inferenceConfig={"maxTokens": 300, "temperature": 0},
    )
    if resultado["stopReason"] != "end_turn":
        raise RuntimeError(f"Resposta interrompida: {resultado['stopReason']}")

    texto = "".join(bloco.get("text", "") for bloco in resultado["output"]["message"]["content"])
    return " ".join(texto.split()), resultado["usage"]


def responder_com_uso(pergunta: str) -> tuple[str, dict[str, int] | None]:
    """Retorna a saída gerada e os tokens, ou None quando o modelo não é chamado."""
    chunk, score = recuperar(pergunta)
    if chunk is None:
        return formatar_nao_encontrado(pergunta, score), None

    resposta, uso = gerar_resposta(pergunta, chunk["texto"])
    if not resposta or SEM_RESPOSTA in resposta:
        return formatar_nao_encontrado(pergunta, score), uso
    return formatar_encontrado(pergunta, resposta, chunk, score), uso


def responder(pergunta: str) -> str:
    """Retorna a resposta gerada pelo modelo ou a mensagem de não encontrado."""
    return responder_com_uso(pergunta)[0]


if __name__ == "__main__":
    perguntas_df = pd.read_csv(PASTA_INSUMOS / "perguntas_gabarito.csv")
    perguntas_teste_df = perguntas_df.loc[
        perguntas_df["pergunta_id"].isin(["P02", "P10"])
    ]

    for _, pergunta in perguntas_teste_df.iterrows():
        print(responder(pergunta["pergunta"]))
        print()
