"""Carrega controles numéricos e a definição declarativa ou seu snapshot."""

from pathlib import Path
import yaml
from . import __version__

ROOT = Path(__file__).resolve().parents[2]


def read_yaml(path):
    with Path(path).open(encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def load_config(path=None, definition_path=ROOT / "questionario.yaml", definition=None):
    generic = definition is not None and definition.get("profile", "generic") != "maize"
    if path is None and generic:
        settings = {
            "consistency_limit": 0.10,
            "sensitivity": {
                "points": 1001,
                "relative": [0.8, 0.9, 1.1, 1.2],
                "indicator_factors": [0.5, 0.8, 1.0, 1.2, 1.5, 2.0],
            },
        }
    else:
        settings = read_yaml(path or ROOT / "config/study.yaml")
    unknown = set(settings) - {"consistency_limit", "sensitivity"}
    if unknown:
        raise ValueError(f"Campos não pertencem aos controles de execução: {sorted(unknown)}")
    from .definition import load_definition, compile_definition

    return {
        **(read_yaml(ROOT / "config/excel.yaml") if not generic else {}),
        **compile_definition(
            load_definition(definition_path) if definition is None else definition
        ),
        **settings,
        "algorithm_version": __version__,
        "semantic_expectations": read_yaml(ROOT / "paper/claims.yaml") if not generic else {},
    }
