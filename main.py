"""Interface de reprodução do estudo."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from ahp_maize.pipeline import run
from ahp_maize.config import load_config


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=Path("Coleta AHP.xlsm"))
    p.add_argument("--output", type=Path, default=Path("outputs"))
    p.add_argument(
        "--config",
        type=Path,
        help="Controles opcionais; estudos genéricos usam os padrões internos",
    )
    p.add_argument(
        "--mode",
        choices=["recorded", "computed"],
        default=None,
        help="Padrão: recorded no Excel; modo salvo no cenário JSON",
    )
    p.add_argument("--language", choices=["pt-BR", "en"], default="pt-BR")
    p.add_argument("--weights", type=float, nargs=3)
    p.add_argument(
        "--formats", nargs="+", choices=["csv", "json", "xlsx"], default=["csv", "json", "xlsx"]
    )
    p.add_argument("--latex", type=Path)
    p.add_argument("--allow-reconstructed", action="store_true")
    p.add_argument("--build-paper", action="store_true")
    p.add_argument("--consistency-limit", type=float)
    p.add_argument("--sensitivity-points", type=int)
    args = p.parse_args()
    if not args.input.exists():
        p.error(
            f"Arquivo de entrada ausente: {args.input}. Consulte docs/input-schema.md; não substituir por reconstrução."
        )
    try:
        result = run(
            args.input,
            args.output,
            args.config,
            args.mode,
            args.language,
            args.weights,
            args.formats,
            args.latex,
            args.allow_reconstructed,
            args.consistency_limit,
            args.sensitivity_points,
        )
        print(result["results"][-1]["priorities"])
        if any(
            m["cr"]
            > (
                args.consistency_limit
                if args.consistency_limit is not None
                else load_config(args.config)["consistency_limit"]
            )
            for r in result["results"]
            for m in r["matrices"]
        ):
            p.exit(
                2, "Inconsistência crítica: RC acima do limite; resultados diagnósticos salvos.\n"
            )
        if args.build_paper:
            import subprocess

            subprocess.run([sys.executable, "scripts/build_paper.py"], check=True)
    except (ValueError, OSError) as exc:
        p.exit(2, f"Erro: {exc}\n")


if __name__ == "__main__":
    main()
