"""Agente de IA (Claude, tool-calling) para consultar a análise da taxa MÚTUA.

Loop manual (não o Tool Runner beta do SDK) — escolha deliberada: para o valor do
projeto como material de estudo/portfólio, vale mais mostrar o mecanismo de
tool-calling da API "por baixo do capô" do que esconder atrás de um wrapper. Ver
docs/decisions.md.
"""

from __future__ import annotations

import json
import os

import anthropic
from dotenv import load_dotenv

from src.agent.tools import TOOL_FUNCS, TOOLS

load_dotenv()

MODEL = "claude-haiku-4-5"
MAX_TOOL_TURNS = 8

SYSTEM_PROMPT = """Você é um analista que ajuda a entender a taxa MÚTUA (cooperativa \
de crédito do sistema CREA/Confea), calculada como:

taxa_mutua = max(min(média(IPCA, INPC, IGP-M), poupança), 0.35%)

Use as ferramentas disponíveis para consultar dados reais (série histórica, \
eventos macro curados, anomalias, sazonalidade de calendário e forecasting) em vez \
de estimar números de memória — sempre que citar um número, baseie-o no resultado \
de uma ferramenta. Responda em português, de forma direta.

Limitações a lembrar ao responder: a relação entre eventos macro e a taxa é \
exploratória e correlacional, não prova causalidade; a série tem poucos pontos \
(~78 meses), o que limita a confiança estatística de padrões sazonais e de \
qualquer modelo de previsão."""


def _executar_tool(nome: str, entrada: dict) -> tuple[list[dict], bool]:
    if nome not in TOOL_FUNCS:
        return [{"type": "text", "text": f"Ferramenta desconhecida: {nome}"}], True

    try:
        resultado = TOOL_FUNCS[nome](**entrada)
    except Exception as exc:  # noqa: BLE001 — erro vira tool_result para o modelo tentar de novo
        return [{"type": "text", "text": f"Erro ao executar {nome}: {exc}"}], True

    if "imagem_base64" in resultado:
        return [
            {"type": "text", "text": resultado["descricao"]},
            {
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": resultado["imagem_base64"]},
            },
        ], False

    return [{"type": "text", "text": json.dumps(resultado, ensure_ascii=False)}], False


def ask(pergunta: str, historico: list[dict] | None = None) -> tuple[str, list[dict]]:
    """Faz uma pergunta ao agente e retorna (resposta_final, historico_atualizado) —
    passe o histórico de volta para continuar a mesma conversa em chamadas seguintes.
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    messages = list(historico or [])
    messages.append({"role": "user", "content": pergunta})

    for _ in range(MAX_TOOL_TURNS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            texto = next((bloco.text for bloco in response.content if bloco.type == "text"), "")
            return texto, messages

        tool_results = []
        for bloco in response.content:
            if bloco.type != "tool_use":
                continue
            conteudo, is_error = _executar_tool(bloco.name, bloco.input)
            tool_results.append(
                {"type": "tool_result", "tool_use_id": bloco.id, "content": conteudo, "is_error": is_error}
            )
        messages.append({"role": "user", "content": tool_results})

    return "(limite de turnos de ferramentas atingido sem resposta final)", messages
