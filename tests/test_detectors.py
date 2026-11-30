import pytest

from farol import config
from farol.detectors import detectar
from farol.generator import gerar


@pytest.fixture(scope="module")
def com_incidentes() -> "object":
    return gerar()


def test_alerta_para_cada_incidente_plantado(com_incidentes: "object") -> None:
    alertas = detectar(com_incidentes)
    for inc in config.INCIDENTES:
        encontrados = [
            a
            for a in alertas
            if a.type == inc.tipo
            and a.client_id == inc.cliente_id
            and a.platform == inc.plataforma
            and a.campaign_id == inc.campanha_id
            and a.start <= inc.fim
            and a.end >= inc.inicio
        ]
        assert encontrados, f"sem alerta {inc.tipo} em {inc.campanha_id}"


def test_sem_falso_positivo_na_carteira_limpa() -> None:
    alertas = detectar(gerar(incluir_incidentes=False))
    assert alertas == []


def test_deterministico(com_incidentes: "object") -> None:
    assert detectar(com_incidentes) == detectar(com_incidentes)
