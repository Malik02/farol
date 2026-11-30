"""CLI: gera a carteira simulada, roda os detectores e exporta o JSON do painel."""

import argparse
from pathlib import Path

from farol import config
from farol.detectors import detectar
from farol.export import construir, escrever
from farol.generator import gerar


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="farol", description="Central de observabilidade de campanhas (demonstração)."
    )
    sub = parser.add_subparsers(dest="comando", required=True)
    build = sub.add_parser("build", help="Gera a carteira simulada e exporta o JSON do painel.")
    build.add_argument("--seed", type=int, default=config.SEED)
    build.add_argument("--out", type=Path, default=Path("web/data/demo.json"))
    agente = sub.add_parser(
        "agent",
        help="Pergunta em linguagem natural sobre a carteira (requer credencial da Anthropic).",
    )
    agente.add_argument("pergunta", nargs="+")
    args = parser.parse_args()

    if args.comando == "agent":
        from farol.agent import responder

        try:
            print(responder(" ".join(args.pergunta)))
        except ImportError:
            raise SystemExit("Instale o extra do agente: make setup") from None
        except Exception as erro:
            raise SystemExit(f"Falha no agente: {erro}") from None
        return

    df = gerar(seed=args.seed)
    alertas = detectar(df)
    escrever(construir(df, alertas, args.seed), args.out)

    print(f"{len(df)} linhas, {len(alertas)} alertas -> {args.out}")
    for tipo in sorted({a.type for a in alertas}):
        total = sum(1 for a in alertas if a.type == tipo)
        print(f"  {tipo}: {total}")


if __name__ == "__main__":
    main()
