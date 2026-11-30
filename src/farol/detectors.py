"""Detectores de anomalia explicáveis sobre a carteira simulada."""

from dataclasses import dataclass
from datetime import date

import pandas as pd

# Limiares escolhidos com folga sobre o ruído do gerador (ver teste de falso positivo).
_LIMIAR_GASTO = 1.8  # gasto diário vs. mediana dos 7 dias anteriores
_LIMIAR_CPA = 1.3  # CPA médio de 7 dias vs. mediana dos 28 dias anteriores
_LIMIAR_CTR = 0.75  # CTR médio da última semana vs. semana anterior
_JANELA_HISTORICO = 14  # dias de histórico para a conversão "esperada"

_SEVERIDADE = {
    "tracking_gap": "alta",
    "spend_spike": "alta",
    "cpa_drift": "média",
    "creative_fatigue": "média",
}


@dataclass(frozen=True)
class Alerta:
    type: str
    severity: str
    client_id: str
    client_name: str
    platform: str
    campaign_id: str
    campaign_name: str
    start: date
    end: date
    metric: str
    value: float
    baseline: float
    message: str


def detectar(df: pd.DataFrame) -> list[Alerta]:
    """Roda as quatro regras em cada série (cliente × plataforma × campanha)."""
    alertas: list[Alerta] = []
    for _, serie in df.groupby(["client_id", "platform", "campaign_id"], sort=True):
        serie = serie.sort_values("date").reset_index(drop=True)
        alertas.extend(_tracking_gap(serie))
        alertas.extend(_spend_spike(serie))
        alertas.extend(_cpa_drift(serie))
        alertas.extend(_creative_fatigue(serie))
    return sorted(alertas, key=lambda a: (a.start, a.type))


def _janelas(datas: pd.Series, sinalizadas: pd.Series) -> list[tuple[int, int]]:
    """Agrupa posições sinalizadas consecutivas (em dias) em janelas."""
    janelas: list[tuple[int, int]] = []
    for i in sinalizadas.to_numpy().nonzero()[0]:
        if janelas and (datas.iloc[i] - datas.iloc[janelas[-1][1]]).days == 1:
            janelas[-1] = (janelas[-1][0], int(i))
        else:
            janelas.append((int(i), int(i)))
    return janelas


def _alerta(
    serie: pd.DataFrame,
    inicio: int,
    fim: int,
    tipo: str,
    metrica: str,
    valor: float,
    referencia: float,
    mensagem: str,
) -> Alerta:
    linha = serie.iloc[inicio]
    return Alerta(
        type=tipo,
        severity=_SEVERIDADE[tipo],
        client_id=linha["client_id"],
        client_name=linha["client_name"],
        platform=linha["platform"],
        campaign_id=linha["campaign_id"],
        campaign_name=linha["campaign_name"],
        start=serie["date"].iloc[inicio].date(),
        end=serie["date"].iloc[fim].date(),
        metric=metrica,
        value=float(valor),
        baseline=float(referencia),
        message=mensagem,
    )


def _tracking_gap(serie: pd.DataFrame) -> list[Alerta]:
    """Conversões quase zeradas com gasto e impressões normais: tracking quebrado."""
    esperado = serie["conversions"].shift(1).rolling(_JANELA_HISTORICO, min_periods=7).median()
    sinal = (
        (serie["spend"] > 0)
        & (serie["impressions"] > 0)
        & esperado.notna()
        & (serie["conversions"] <= 0.1 * esperado)
    )
    alertas: list[Alerta] = []
    for inicio, fim in _janelas(serie["date"], sinal):
        if fim - inicio + 1 < 2:
            continue
        alertas.append(
            _alerta(
                serie,
                inicio,
                fim,
                "tracking_gap",
                "conversions",
                serie["conversions"].iloc[inicio : fim + 1].mean(),
                esperado.iloc[inicio],
                "Conversões praticamente zeradas com gasto e impressões normais — "
                "verificar pixel, tag e eventos de conversão.",
            )
        )
    return alertas


def _spend_spike(serie: pd.DataFrame) -> list[Alerta]:
    """Gasto diário muito acima do padrão recente."""
    referencia = serie["spend"].shift(1).rolling(7, min_periods=5).median()
    sinal = referencia.notna() & (serie["spend"] >= _LIMIAR_GASTO * referencia)
    alertas: list[Alerta] = []
    for inicio, fim in _janelas(serie["date"], sinal):
        gasto = float(serie["spend"].iloc[inicio : fim + 1].max())
        base = float(referencia.iloc[inicio])
        pct = (gasto / base - 1.0) * 100.0
        alertas.append(
            _alerta(
                serie,
                inicio,
                fim,
                "spend_spike",
                "spend",
                gasto,
                base,
                f"Gasto {pct:.0f}% acima do padrão de 7 dias — "
                "checar orçamento, lance ou erro de veiculação.",
            )
        )
    return alertas


def _cpa_drift(serie: pd.DataFrame) -> list[Alerta]:
    """CPA subindo de forma sustentada contra a referência de 28 dias."""
    conversoes = serie["conversions"]
    cpa = serie["spend"] / conversoes.where(conversoes > 0)
    curto = cpa.rolling(7, min_periods=5).mean()
    referencia = cpa.shift(7).rolling(28, min_periods=14).median()
    sinal = referencia.notna() & curto.notna() & (curto >= _LIMIAR_CPA * referencia)
    alertas: list[Alerta] = []
    for inicio, fim in _janelas(serie["date"], sinal):
        if fim - inicio + 1 < 2:
            continue
        valor = float(curto.iloc[fim])
        base = float(referencia.iloc[fim])
        pct = (valor / base - 1.0) * 100.0
        alertas.append(
            _alerta(
                serie,
                inicio,
                fim,
                "cpa_drift",
                "cpa",
                valor,
                base,
                f"CPA de 7 dias {pct:.0f}% acima da referência de 28 dias — "
                "verificar público, criativo e pressão de leilão.",
            )
        )
    return alertas


def _creative_fatigue(serie: pd.DataFrame) -> list[Alerta]:
    """CTR em queda por duas semanas com investimento estável: criativo saturando."""
    ctr = serie["clicks"] / serie["impressions"].where(serie["impressions"] > 0)
    semana_anterior = ctr.shift(7).rolling(7, min_periods=6).mean()
    ultima_semana = ctr.rolling(7, min_periods=6).mean()
    gasto_anterior = serie["spend"].shift(7).rolling(7, min_periods=6).mean()
    gasto_atual = serie["spend"].rolling(7, min_periods=6).mean()
    sinal = (
        semana_anterior.notna()
        & ultima_semana.notna()
        & (gasto_atual >= 0.7 * gasto_anterior)
        & (ultima_semana <= _LIMIAR_CTR * semana_anterior)
    )
    alertas: list[Alerta] = []
    for inicio, fim in _janelas(serie["date"], sinal):
        anterior = float(semana_anterior.iloc[fim])
        atual = float(ultima_semana.iloc[fim])
        queda = (1.0 - atual / anterior) * 100.0
        alertas.append(
            _alerta(
                serie,
                inicio,
                fim,
                "creative_fatigue",
                "ctr",
                atual,
                anterior,
                f"CTR caiu {queda:.0f}% em duas semanas com investimento estável — "
                "criativo saturando, avaliar substituição.",
            )
        )
    return alertas
