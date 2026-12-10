"""Carrega os controles e a definição fixa do método; dados vêm do leitor Excel."""

from pathlib import Path
import yaml
from . import __version__

ROOT = Path(__file__).resolve().parents[2]


def read_yaml(path):
    with Path(path).open(encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def load_config(path=ROOT / "config/study.yaml"):
    settings = read_yaml(path)
    unknown = set(settings) - {"consistency_limit", "sensitivity"}
    if unknown:
        raise ValueError(f"Campos não pertencem aos controles de execução: {sorted(unknown)}")
    return {
        **read_yaml(ROOT / "config/model.yaml"),
        **settings,
        "algorithm_version": __version__,
        "semantic_expectations": read_yaml(ROOT / "paper/claims.yaml"),
    }
