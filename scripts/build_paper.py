"""Compila versão final somente após revisão editorial vinculada aos dados."""

import argparse
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build(draft=False):
    paper = ROOT / "paper"
    generated = paper / "generated"
    review = json.loads((generated / "review.json").read_text())
    if not draft and review.get("semantic_blocked", False):
        raise ValueError(
            "Texto ou fonte incompatível com a referência editorial: revisão humana necessária. Consulte paper/generated/review.json; gere --draft para inspecionar."
        )
    text = (paper / "main.tex").read_text()
    for item in re.findall(r"\\(?:input|includegraphics)(?:\[[^]]*\])?\{([^}]+)\}", text):
        if not (paper / item).exists():
            raise ValueError(f"Recurso ausente: {item}")
    build_dir = paper / "build"
    build_dir.mkdir(exist_ok=True)
    if shutil.which("latexmk"):
        cmd = [
            "latexmk",
            "-pdf",
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-outdir=build",
            "main.tex",
        ]
    elif shutil.which("tectonic"):
        cmd = ["tectonic", "--keep-logs", "--outdir", "build", "main.tex"]
    else:
        raise ValueError("Instale latexmk + TeX Live ou tectonic")
    proc = subprocess.run(cmd, cwd=paper, capture_output=True, text=True, timeout=240)
    (build_dir / "compiler.txt").write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise ValueError("Falha de compilação; consulte paper/build/compiler.txt")
    log = (
        (build_dir / "main.log").read_text(errors="replace")
        if (build_dir / "main.log").exists()
        else proc.stdout + proc.stderr
    )
    problems = re.findall(
        r"(?:Missing character|Citation.*undefined|Reference.*undefined|Undefined control sequence|Overfull \\[hv]box)",
        log,
    )
    if problems:
        raise ValueError(f"Pendências de compilação: {problems}")
    name = "artigo_revisao" if draft else "artigo_cientifico"
    shutil.copyfile(build_dir / "main.pdf", build_dir / f"{name}.pdf")
    with zipfile.ZipFile(build_dir / f"overleaf_{name}.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paper.rglob("*"):
            if (
                path.is_file()
                and "build" not in path.relative_to(paper).parts
                and "original" not in path.relative_to(paper).parts
            ):
                archive.write(path, path.relative_to(paper))
    return build_dir / f"{name}.pdf"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()
    try:
        print(build(args.draft))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Erro: {exc}\n")
