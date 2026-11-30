"""Gera a carteira simulada: métricas diárias por campanha, com incidentes plantados."""

import numpy as np
import pandas as pd

from farol import config

# Fator por dia da semana (segunda a domingo): varejo e assinatura vendem mais no meio da semana.
_DIAS_SEMANA = np.array([1.06, 1.02, 1.00, 0.98, 1.04, 0.92, 0.88])


def gerar(seed: int = config.SEED, incluir_incidentes: bool = True) -> pd.DataFrame:
    """Gera todas as séries diárias da carteira fictícia, ordenadas e determinísticas."""
    datas = pd.date_range(config.PERIODO_INICIO, periods=config.PERIODO_DIAS, freq="D")
    partes: list[pd.DataFrame] = []
    ordem = 0
    for cliente in config.CLIENTES:
        for plataforma in cliente.plataformas:
            for campanha in plataforma.campanhas:
                rng = np.random.default_rng([seed, ordem])
                ordem += 1
                partes.append(
                    _serie(rng, datas, cliente, plataforma.nome, campanha, incluir_incidentes)
                )
    df = pd.concat(partes, ignore_index=True)
    df["impressions"] = df["impressions"].astype("int64")
    df["clicks"] = df["clicks"].astype("int64")
    return df.sort_values(["client_id", "platform", "campaign_id", "date"], ignore_index=True)


def _serie(
    rng: np.random.Generator,
    datas: pd.DatetimeIndex,
    cliente: config.Cliente,
    plataforma: str,
    campanha: config.Campanha,
    incluir_incidentes: bool,
) -> pd.DataFrame:
    dias = np.arange(len(datas))
    sazonalidade = _DIAS_SEMANA[datas.day_of_week.to_numpy()]
    onda = 1.0 + 0.10 * np.sin(2 * np.pi * dias / 67.0 + rng.uniform(0.0, 2 * np.pi))
    gasto = campanha.gasto_dia * sazonalidade * onda * rng.lognormal(0.0, 0.10, len(dias))
    cpm = campanha.cpm * rng.lognormal(0.0, 0.08, len(dias))
    ctr = campanha.ctr * rng.lognormal(0.0, 0.08, len(dias))
    cvr = campanha.cvr * rng.lognormal(0.0, 0.10, len(dias))
    if incluir_incidentes:
        _aplicar_incidentes(datas, gasto, ctr, cvr, cliente.id, plataforma, campanha.id)
    impressoes = gasto / (cpm / 1000.0)
    cliques = impressoes * ctr
    conversoes = cliques * cvr
    receita = conversoes * campanha.ticket * rng.lognormal(0.0, 0.05, len(dias))
    return pd.DataFrame(
        {
            "date": datas,
            "client_id": cliente.id,
            "client_name": cliente.nome,
            "platform": plataforma,
            "campaign_id": campanha.id,
            "campaign_name": campanha.nome,
            "spend": np.round(gasto, 2),
            "impressions": np.round(impressoes),
            "clicks": np.round(cliques),
            "conversions": np.round(conversoes, 2),
            "revenue": np.round(receita, 2),
        }
    )


def _aplicar_incidentes(
    datas: pd.DatetimeIndex,
    gasto: np.ndarray,
    ctr: np.ndarray,
    cvr: np.ndarray,
    cliente_id: str,
    plataforma: str,
    campanha_id: str,
) -> None:
    """Aplica os fatores de incidente direto nas curvas da série (in-place)."""
    for incidente in config.INCIDENTES:
        alvo = (incidente.cliente_id, incidente.plataforma, incidente.campanha_id)
        if alvo != (cliente_id, plataforma, campanha_id):
            continue
        mascara = (datas.date >= incidente.inicio) & (datas.date <= incidente.fim)
        posicoes = np.nonzero(mascara)[0]
        if posicoes.size == 0:
            continue
        if incidente.tipo == "tracking_gap":
            cvr[posicoes] = 0.0
        elif incidente.tipo == "spend_spike":
            gasto[posicoes] *= 2.3
        else:
            final = 0.55 if incidente.tipo == "cpa_drift" else 0.45
            total = max((incidente.fim - incidente.inicio).days, 1)
            pos = np.asarray((datas[posicoes] - pd.Timestamp(incidente.inicio)).days, dtype=float)
            fator = 1.0 - (1.0 - final) * pos / total
            if incidente.tipo == "cpa_drift":
                cvr[posicoes] *= fator
            else:
                ctr[posicoes] *= fator
