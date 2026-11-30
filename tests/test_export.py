import pandas as pd

from farol import config
from farol.detectors import detectar
from farol.export import construir
from farol.generator import gerar


def test_contrato_do_json() -> None:
    df = gerar()
    alertas = detectar(df)
    payload = construir(df, alertas, seed=7)

    assert set(payload) == {"meta", "series", "alerts", "questions"}
    assert len(payload["questions"]) == 4  # type: ignore[arg-type]
    assert str(payload["meta"]["disclaimer"]).startswith("Dados 100% simulados")  # type: ignore[index]
    plataformas = sum(len(cliente.plataformas) for cliente in config.CLIENTES)
    assert len(payload["series"]) == plataformas * config.PERIODO_DIAS  # type: ignore[arg-type]
    assert len(payload["alerts"]) == len(alertas)  # type: ignore[arg-type]
    assert all(
        {"date", "client", "platform", "spend", "cpa"} <= set(item) for item in payload["series"]
    )  # type: ignore[arg-type]


def test_cpa_nulo_quando_nao_ha_conversao() -> None:
    linha = {
        "date": pd.Timestamp("2026-06-01"),
        "client_id": "aurora",
        "client_name": "Aurora Beleza",
        "platform": "meta",
        "campaign_id": "aurora-meta-aquisicao",
        "campaign_name": "Aquisição — Meta",
        "spend": 100.0,
        "impressions": 1000,
        "clicks": 10,
        "conversions": 0.0,
        "revenue": 0.0,
    }
    payload = construir(pd.DataFrame([linha]), [], seed=1)
    assert payload["series"][0]["cpa"] is None  # type: ignore[index]
