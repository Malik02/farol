"""Configuração da carteira fictícia e dos incidentes plantados."""

from dataclasses import dataclass
from datetime import date

PERIODO_INICIO = date(2026, 6, 1)
PERIODO_DIAS = 180
SEED = 7


@dataclass(frozen=True)
class Campanha:
    id: str
    nome: str
    gasto_dia: float
    cpm: float
    ctr: float
    cvr: float
    ticket: float


@dataclass(frozen=True)
class Plataforma:
    nome: str
    campanhas: tuple[Campanha, ...]


@dataclass(frozen=True)
class Cliente:
    id: str
    nome: str
    plataformas: tuple[Plataforma, ...]


CLIENTES: tuple[Cliente, ...] = (
    Cliente(
        "aurora",
        "Aurora Beleza",
        (
            Plataforma(
                "meta",
                (
                    Campanha(
                        "aurora-meta-aquisicao",
                        "Aquisição — Meta",
                        520.0,
                        34.0,
                        0.014,
                        0.032,
                        128.0,
                    ),
                    Campanha(
                        "aurora-meta-rmkt", "Remarketing — Meta", 240.0, 42.0, 0.021, 0.058, 118.0
                    ),
                ),
            ),
            Plataforma(
                "google",
                (
                    Campanha(
                        "aurora-google-search", "Search — Google", 310.0, 22.0, 0.031, 0.041, 136.0
                    ),
                ),
            ),
            Plataforma(
                "tiktok",
                (
                    Campanha(
                        "aurora-tiktok-criativos",
                        "Criativos — TikTok",
                        280.0,
                        18.0,
                        0.009,
                        0.018,
                        105.0,
                    ),
                ),
            ),
        ),
    ),
    Cliente(
        "casa_norte",
        "Casa Norte",
        (
            Plataforma(
                "google",
                (
                    Campanha(
                        "casa-google-pmax", "Performance Max", 640.0, 26.0, 0.024, 0.028, 210.0
                    ),
                    Campanha(
                        "casa-google-rmkt", "Remarketing — Google", 300.0, 31.0, 0.035, 0.062, 195.0
                    ),
                ),
            ),
            Plataforma(
                "tiktok",
                (
                    Campanha(
                        "casa-tiktok-aquisicao",
                        "Aquisição — TikTok",
                        260.0,
                        19.0,
                        0.010,
                        0.016,
                        200.0,
                    ),
                ),
            ),
            Plataforma(
                "meta",
                (
                    Campanha(
                        "casa-meta-aquisicao", "Aquisição — Meta", 430.0, 38.0, 0.012, 0.019, 205.0
                    ),
                ),
            ),
        ),
    ),
    Cliente(
        "viva",
        "Viva Fitness",
        (
            Plataforma(
                "meta",
                (
                    Campanha(
                        "viva-meta-aquisicao", "Assinatura — Meta", 350.0, 33.0, 0.011, 0.026, 79.0
                    ),
                ),
            ),
            Plataforma(
                "tiktok",
                (
                    Campanha(
                        "viva-tiktok-aquisicao",
                        "Assinatura — TikTok",
                        260.0,
                        17.0,
                        0.008,
                        0.021,
                        75.0,
                    ),
                ),
            ),
            Plataforma(
                "google",
                (
                    Campanha(
                        "viva-google-search", "Search — Google", 220.0, 21.0, 0.028, 0.035, 82.0
                    ),
                ),
            ),
        ),
    ),
)


@dataclass(frozen=True)
class Incidente:
    tipo: str
    cliente_id: str
    plataforma: str
    campanha_id: str
    inicio: date
    fim: date


INCIDENTES: tuple[Incidente, ...] = (
    Incidente(
        "tracking_gap",
        "aurora",
        "meta",
        "aurora-meta-aquisicao",
        date(2026, 9, 15),
        date(2026, 9, 17),
    ),
    Incidente(
        "spend_spike",
        "casa_norte",
        "google",
        "casa-google-rmkt",
        date(2026, 10, 6),
        date(2026, 10, 7),
    ),
    Incidente(
        "cpa_drift", "viva", "tiktok", "viva-tiktok-aquisicao", date(2026, 9, 2), date(2026, 9, 13)
    ),
    Incidente(
        "creative_fatigue",
        "aurora",
        "tiktok",
        "aurora-tiktok-criativos",
        date(2026, 10, 25),
        date(2026, 11, 14),
    ),
)
