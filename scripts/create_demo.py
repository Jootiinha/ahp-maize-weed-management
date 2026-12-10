"""Reconstrução explícita dos arquivos legados; NÃO produz coleta primária."""

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from openpyxl import Workbook
from ahp_maize.config import ROOT, load_config
from ahp_maize.pairwise import convert


def create(path):
    config = load_config()
    from ahp_maize.config import read_yaml

    metadata = read_yaml(ROOT / "tests/fixtures/demo_metadata.yaml")
    config.update(metadata)
    book = Workbook()
    ws = book.active
    ws.title = "Fazenda"
    ws.append(["campo", "valor"])
    ws.append(["provenance", "reconstructed"])
    ws.append(["study_metadata", json.dumps(metadata, ensure_ascii=False)])
    ws.append(["source", "analise.py e manuscrito; planilha original ausente"])
    d = [
        [450, 450, 376.43, 153.93],
        [0.125, 0.3333, 1, 0.1667],
        [24, 8, 2, 8],
        [90, 85, 90, 95],
        [4, 10, 3, 3],
        [0, 720, 216, 5.4],
        [0, 0, 1.1, 0],
    ]
    ws = book.create_sheet("Dados")
    ws.append(["indicador", "unidade", "A1", "A2", "A3", "A4", "fonte", "observacao"])
    for row, s in zip(d, config["indicators"], strict=True):
        ws.append(
            [
                s["id"],
                s["unit"],
                *row,
                "Legado analise.py/manuscrito",
                "Reconstruído; não coleta primária",
            ]
        )
    with (ROOT / "dados/criterios.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for i, name in enumerate(config["schema"]["sheets"]["participants"]):
        ws = book.create_sheet(name)
        ws.append(["questao", "razao_A_B", "justificativa"])
        q = [float(r["razao_A_B"]) for r in rows if r["perfil"] == f"P{i + 1}"]
        for row, s in zip(d, config["indicators"], strict=True):
            a = convert(row, s["benefit"], s["ordinal"])
            q.extend(a[j, k] for j in range(4) for k in range(j + 1, 4))
        for k, v in enumerate(q):
            ws.append(
                [
                    f"Q{k + 1:02d}",
                    v,
                    "Reconstrução: Q01–Q09 CSV legado; demais calculados, não transcrição",
                ]
            )
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


if __name__ == "__main__":
    create(ROOT / "data/processed/demo_reconstructed.xlsx")
