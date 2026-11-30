from datetime import timedelta

import pandas as pd

from farol import config
from farol.generator import gerar


def test_schema_e_periodo() -> None:
    df = gerar()
    assert list(df.columns) == [
        "date",
        "client_id",
        "client_name",
        "platform",
        "campaign_id",
        "campaign_name",
        "spend",
        "impressions",
        "clicks",
        "conversions",
        "revenue",
    ]
    assert df["date"].min().date() == config.PERIODO_INICIO
    fim = config.PERIODO_INICIO + timedelta(days=config.PERIODO_DIAS - 1)
    assert df["date"].max().date() == fim
    assert (df[["spend", "impressions", "clicks", "conversions", "revenue"]] >= 0).all().all()


def test_deterministico() -> None:
    pd.testing.assert_frame_equal(gerar(seed=3), gerar(seed=3))
    assert not gerar(seed=3).equals(gerar(seed=4))


def test_incidente_tracking_gap_plantado() -> None:
    df = gerar()
    inc = next(i for i in config.INCIDENTES if i.tipo == "tracking_gap")
    janela = df[
        (df["campaign_id"] == inc.campanha_id)
        & (df["date"].dt.date >= inc.inicio)
        & (df["date"].dt.date <= inc.fim)
    ]
    assert len(janela) == (inc.fim - inc.inicio).days + 1
    assert (janela["conversions"] == 0).all()
    assert (janela["spend"] > 0).all()
