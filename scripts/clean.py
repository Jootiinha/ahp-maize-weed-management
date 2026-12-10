"""Limpa apenas caches e arquivos auxiliares de compilação, preservando resultados."""

from pathlib import Path

for directory in [Path("paper/build"), Path(".pytest_cache"), Path(".ruff_cache")]:
    if directory.exists():
        for path in directory.rglob("*"):
            if path.is_file() and path.suffix in {
                ".aux",
                ".log",
                ".out",
                ".toc",
                ".fls",
                ".fdb_latexmk",
            }:
                path.unlink()
