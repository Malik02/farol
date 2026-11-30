"""Contrato JSON consumido pelo painel estático."""

import json
from pathlib import Path

import pandas as pd

from farol import config
from farol.detectors import Alerta
from farol.respostas import perguntas_demo

AVISO = "Dados 100% simulados para demonstração. Nenhum dado real de cliente."


def construir(df: pd.DataFrame, alertas: list[Alerta], seed: int) -> dict[str, object]:
    """Monta o payload do painel: metadados, série diária por plataforma e alertas."""
    agregado = (
        df.groupby(["client_id", "platform", "date"], as_index=False)
        .agg(
            spend=("spend", "sum"),
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            conversions=("conversions", "sum"),
            revenue=("revenue", "sum"),
        )
        .sort_values(["client_id", "platform", "date"])
    )
    series: list[dict[str, object]] = []
    for linha in agregado.itertuples(index=False):
        series.append(
            {
                "client": linha.client_id,
                "platform": linha.platform,
                "date": linha.date.strftime("%Y-%m-%d"),
                "spend": round(float(linha.spend), 2),
                "impressions": int(linha.impressions),
                "clicks": int(linha.clicks),
                "conversions": round(float(linha.conversions), 2),
                "revenue": round(float(linha.revenue), 2),
                "cpa": round(float(linha.spend) / float(linha.conversions), 2)
                if linha.conversions > 0
                else None,
            }
        )
    clientes = [
        {"id": c.id, "name": c.nome, "platforms": [p.nome for p in c.plataformas]}
        for c in config.CLIENTES
    ]
    return {
        "meta": {
            "seed": seed,
            "start": config.PERIODO_INICIO.isoformat(),
            "days": config.PERIODO_DIAS,
            "clients": clientes,
            "disclaimer": AVISO,
        },
        "series": series,
        "alerts": [_alerta_dict(a) for a in alertas],
        "questions": perguntas_demo(df, alertas),
    }


def escrever(payload: dict[str, object], destino: Path) -> None:
    """Escreve o JSON compacto (UTF-8) que o painel carrega."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    conteudo = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    destino.write_text(conteudo + "\n", encoding="utf-8")


def _alerta_dict(alerta: Alerta) -> dict[str, object]:
    # CTR é uma taxa pequena (~0,005); 2 casas a zerariam no JSON do painel.
    precisao = 5 if alerta.metric == "ctr" else 2
    return {
        "type": alerta.type,
        "severity": alerta.severity,
        "client": alerta.client_id,
        "client_name": alerta.client_name,
        "platform": alerta.platform,
        "campaign": alerta.campaign_id,
        "campaign_name": alerta.campaign_name,
        "start": alerta.start.isoformat(),
        "end": alerta.end.isoformat(),
        "metric": alerta.metric,
        "value": round(alerta.value, precisao),
        "baseline": round(alerta.baseline, precisao),
        "message": alerta.message,
    }
