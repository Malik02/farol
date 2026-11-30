"""Respostas pré-calculadas do agente para a demonstração estática."""

from datetime import date

import pandas as pd

from farol.detectors import Alerta

JANELA_DIAS = 90
NOMES_PLATAFORMA = {"meta": "Meta", "google": "Google Ads", "tiktok": "TikTok"}
NOMES_TIPO = {
    "tracking_gap": "Tracking",
    "spend_spike": "Gasto",
    "cpa_drift": "CPA",
    "creative_fatigue": "Criativo",
}


def perguntas_demo(df: pd.DataFrame, alertas: list[Alerta]) -> list[dict[str, str]]:
    """Monta quatro perguntas de exemplo com respostas calculadas dos dados publicados."""
    datas = sorted(df["date"].dt.date.unique())
    inicio = datas[max(0, len(datas) - JANELA_DIAS)]
    janela = df[df["date"].dt.date >= inicio]
    alertas_janela = [a for a in alertas if a.end >= inicio and a.start <= datas[-1]]
    return [
        _pergunta_alertas(alertas_janela),
        _pergunta_cpa(janela, alertas_janela),
        _pergunta_gasto(janela),
        _pergunta_clientes(janela, alertas_janela),
    ]


def _pergunta_alertas(alertas: list[Alerta]) -> dict[str, str]:
    altas = sum(1 for a in alertas if a.severity == "alta")
    if not alertas:
        resposta = "Nenhum alerta nos últimos 90 dias — a carteira está limpa."
    else:
        cabecalho = (
            f"{len(alertas)} alertas nos últimos {JANELA_DIAS} dias: "
            f"{altas} de severidade alta e {len(alertas) - altas} média."
        )
        linhas = []
        for alerta in alertas:
            resumo = alerta.message.split(" — ")[0]
            linha = (
                f"• {'Alta' if alerta.severity == 'alta' else 'Média'} · "
                f"{NOMES_TIPO.get(alerta.type, alerta.type)} — {alerta.campaign_name} "
                f"({alerta.client_name}): {resumo} "
                f"Janela: {_data(alerta.start)} a {_data(alerta.end)}."
            )
            linhas.append(linha)
        resposta = cabecalho + "\n" + "\n".join(linhas)
    return {
        "id": "alertas",
        "pergunta": "Quais alertas estão abertos?",
        "resposta": resposta,
    }


def _pergunta_cpa(janela: pd.DataFrame, alertas: list[Alerta]) -> dict[str, str]:
    fadiga = next((a for a in alertas if a.type == "creative_fatigue"), None)
    if fadiga is None:
        return {
            "id": "cpa-aurora",
            "pergunta": "Por que o CPA da Aurora subiu?",
            "resposta": "Não há alerta de fadiga de criativo nos últimos 90 dias.",
        }
    cascata = next(
        (a for a in alertas if a.type == "cpa_drift" and a.campaign_id == fadiga.campaign_id),
        None,
    )
    do_cliente = janela[janela["client_id"] == fadiga.client_id]
    gasto = float(do_cliente["spend"].sum())
    conversoes = float(do_cliente["conversions"].sum())
    cpa = gasto / conversoes if conversoes else 0.0
    queda = (1 - fadiga.value / fadiga.baseline) * 100 if fadiga.baseline else 0.0

    partes = [
        f"O CPA da {fadiga.client_name} está em {_brl(cpa)} nos últimos {JANELA_DIAS} dias.",
        f"O sinal mais forte é a fadiga de criativo em {fadiga.campaign_name}: o CTR caiu "
        f"{_pct(queda)} em duas semanas com investimento estável.",
    ]
    if cascata is not None:
        alta = (cascata.value / cascata.baseline - 1) * 100 if cascata.baseline else 0.0
        partes.append(
            f"Como entram menos cliques pelo mesmo gasto, o CPA de 7 dias subiu para "
            f"{_brl(cascata.value)}, {_pct(alta)} acima da referência de {_brl(cascata.baseline)}."
        )
    partes.append("Ação: trocar o criativo e acompanhar o CPA pelos próximos 7 dias.")
    return {
        "id": "cpa-aurora",
        "pergunta": "Por que o CPA da Aurora subiu?",
        "resposta": " ".join(partes),
    }


def _pergunta_gasto(janela: pd.DataFrame) -> dict[str, str]:
    total = float(janela["spend"].sum())
    por_plataforma = janela.groupby("platform")["spend"].sum().sort_values(ascending=False)
    linhas = []
    for plataforma, gasto in por_plataforma.items():
        parte = gasto / total * 100 if total else 0.0
        nome = NOMES_PLATAFORMA.get(str(plataforma), str(plataforma))
        linhas.append(f"• {nome}: {_brl(float(gasto))} ({_pct(parte)})")
    maior = NOMES_PLATAFORMA.get(str(por_plataforma.index[0]), str(por_plataforma.index[0]))
    resposta = (
        f"Nos últimos {JANELA_DIAS} dias o investimento foi de {_brl(total)}:\n"
        + "\n".join(linhas)
        + f"\nA maior fatia está em {maior}."
    )
    return {
        "id": "gasto",
        "pergunta": "Onde o dinheiro está indo?",
        "resposta": resposta,
    }


def _pergunta_clientes(janela: pd.DataFrame, alertas: list[Alerta]) -> dict[str, str]:
    por_cliente = (
        janela.groupby(["client_id", "client_name"])
        .agg(spend=("spend", "sum"), conversions=("conversions", "sum"))
        .reset_index()
        .sort_values("spend", ascending=False)
    )
    linhas = []
    for linha in por_cliente.itertuples(index=False):
        cpa = float(linha.spend) / float(linha.conversions) if linha.conversions else 0.0
        quantidade = sum(1 for a in alertas if a.client_id == linha.client_id)
        linhas.append(
            f"• {linha.client_name}: {_brl(float(linha.spend))}, "
            f"{_num(float(linha.conversions))} conversões, CPA {_brl(cpa)}, "
            f"{quantidade} alerta(s)."
        )
    resposta = f"Resumo por cliente (últimos {JANELA_DIAS} dias):\n" + "\n".join(linhas)
    return {
        "id": "clientes",
        "pergunta": "Como está cada cliente?",
        "resposta": resposta,
    }


def _brl(valor: float) -> str:
    return f"R$ {_num(valor)}"


def _num(valor: float, casas: int = 0) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(valor: float) -> str:
    return f"{_num(valor)}%"


def _data(dia: date) -> str:
    return f"{dia:%d/%m}"
