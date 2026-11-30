from farol.detectors import detectar
from farol.generator import gerar
from farol.respostas import perguntas_demo


def test_perguntas_demo_contrato() -> None:
    df = gerar()
    perguntas = perguntas_demo(df, detectar(df))
    assert len(perguntas) == 4
    assert len({p["id"] for p in perguntas}) == 4
    for pergunta in perguntas:
        assert pergunta["pergunta"]
        assert pergunta["resposta"]


def test_resposta_do_cpa_cita_a_fadiga() -> None:
    df = gerar()
    respostas = {p["id"]: p["resposta"] for p in perguntas_demo(df, detectar(df))}
    assert "CTR" in respostas["cpa-aurora"]
    assert "TikTok" in respostas["cpa-aurora"]
    assert "R$" in respostas["cpa-aurora"]
    assert "R$" in respostas["gasto"]
    assert "R$" in respostas["clientes"]
    assert len(respostas["alertas"]) > 0
