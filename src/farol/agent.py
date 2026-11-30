"""Agente local: perguntas em linguagem natural sobre a carteira, com SQL somente leitura."""

import re
import sqlite3
from typing import Any

import pandas as pd

from farol.detectors import Alerta, detectar
from farol.generator import gerar

MODELO = "claude-opus-5-5"
MAX_LINHAS = 50
MAX_TURNOS = 6

_SYSTEM = """Você é o Farol, analista de dados de mídia paga de uma agência.
Responda em português do Brasil, direto, em no máximo 8 linhas, sempre citando os números.
A carteira é 100% simulada (demonstração); nunca diga ou insinue que são dados
reais de clientes. Antes de afirmar qualquer número, consulte o banco com a
ferramenta consultar_sql. Nunca invente valores.
Tabelas disponíveis (SQLite):
- serie(client_id, client_name, platform, campaign_id, campaign_name,
  date TEXT 'YYYY-MM-DD', spend REAL, impressions INTEGER, clicks INTEGER,
  conversions REAL, revenue REAL)
- alertas(type, severity, client_id, campaign_id, campaign_name, start TEXT,
  end TEXT, metric, value REAL, baseline REAL, message TEXT)
Os valores estão em reais (BRL). Formate números em pt-BR (R$ 1.234,56)."""

_FERRAMENTA: Any = {
    "name": "consultar_sql",
    "description": (
        "Executa uma única consulta SELECT/WITH no banco da carteira de campanhas "
        "e devolve até 50 linhas."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "consulta": {
                "type": "string",
                "description": "Instrução SQLite somente leitura, sem ponto e vírgula.",
            }
        },
        "required": ["consulta"],
        "additionalProperties": False,
    },
}

# Atalho local: prefixo SELECT/WITH + blacklist de palavras. Se um dia o agente
# atender mais de uma pessoa, troque por um authorizer do SQLite.
_PROIBIDAS = re.compile(
    r"(?i)\b(insert|update|delete|drop|alter|attach|detach|pragma|vacuum|create|replace|trigger)\b"
)


def responder(pergunta: str) -> str:
    """Roda o agente sobre a carteira simulada e devolve a resposta final em texto."""
    import anthropic

    df = gerar()
    conexao = _montar_banco(df, detectar(df))
    cliente = anthropic.Anthropic()

    # O tool_runner do SDK usa message threads (beta) e falhou no replay do
    # histórico; o loop manual é o caminho documentado e explícito.
    mensagens: list[Any] = [{"role": "user", "content": pergunta}]
    resposta = None
    for _ in range(MAX_TURNOS):
        resposta = cliente.beta.messages.create(
            model=MODELO,
            max_tokens=16000,
            system=_SYSTEM,
            tools=[_FERRAMENTA],
            messages=mensagens,
            thinking={"type": "adaptive"},
            output_config={"effort": "medium"},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        if resposta.stop_reason == "refusal":
            return "O agente recusou responder a esta pergunta."
        mensagens.append({"role": "assistant", "content": resposta.content})
        blocos = [bloco for bloco in resposta.content if bloco.type == "tool_use"]
        if not blocos:
            break
        resultados = []
        for bloco in blocos:
            consulta = bloco.input.get("consulta", "")
            try:
                saida = _executar(conexao, str(consulta))
            except ValueError as erro:
                saida = f"Erro: {erro}"
            except sqlite3.Error as erro:
                saida = f"Erro de SQL: {erro}"
            resultados.append(
                {"type": "tool_result", "tool_use_id": bloco.id, "content": saida}
            )
        mensagens.append({"role": "user", "content": resultados})

    if resposta is None:
        return "O agente não retornou resposta."
    textos = [bloco.text for bloco in resposta.content if bloco.type == "text"]
    return "\n".join(textos).strip() or "Sem resposta em texto."


def _montar_banco(df: pd.DataFrame, alertas: list[Alerta]) -> sqlite3.Connection:
    conexao = sqlite3.connect(":memory:")
    serie = df.copy()
    serie["date"] = serie["date"].dt.strftime("%Y-%m-%d")
    serie.to_sql("serie", conexao, index=False)
    registros = [
        {
            "type": alerta.type,
            "severity": alerta.severity,
            "client_id": alerta.client_id,
            "campaign_id": alerta.campaign_id,
            "campaign_name": alerta.campaign_name,
            "start": alerta.start.isoformat(),
            "end": alerta.end.isoformat(),
            "metric": alerta.metric,
            "value": alerta.value,
            "baseline": alerta.baseline,
            "message": alerta.message,
        }
        for alerta in alertas
    ]
    pd.DataFrame(registros).to_sql("alertas", conexao, index=False)
    return conexao


def _executar(conexao: sqlite3.Connection, consulta: str) -> str:
    limpa = consulta.strip().rstrip(";")
    if ";" in limpa:
        raise ValueError("envie uma única instrução, sem ponto e vírgula")
    if not re.match(r"(?is)^(select|with)\b", limpa):
        raise ValueError("apenas consultas SELECT ou WITH são permitidas")
    if _PROIBIDAS.search(limpa):
        raise ValueError("a consulta contém um comando não permitido")
    cursor = conexao.execute(limpa)
    colunas = [descricao[0] for descricao in cursor.description or []]
    linhas = cursor.fetchmany(MAX_LINHAS)
    corpo = "\n".join(" | ".join(str(valor) for valor in linha) for linha in linhas)
    return f"{' | '.join(colunas)}\n{corpo}\n({len(linhas)} linhas)"
