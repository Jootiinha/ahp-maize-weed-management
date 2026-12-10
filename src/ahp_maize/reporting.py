import csv
import json
from pathlib import Path
from openpyxl import Workbook


def export_tables(tables, output, formats):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    if "json" in formats:
        (output / "tables.json").write_text(
            json.dumps(tables, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    book = Workbook()
    book.remove(book.active)
    for name, rows in tables.items():
        if not rows:
            continue
        headers = list(rows[0])
        clean = [
            [
                json.dumps(r[k], ensure_ascii=False) if isinstance(r[k], (list, dict)) else r[k]
                for k in headers
            ]
            for r in rows
        ]
        if "csv" in formats:
            with (output / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(headers)
                writer.writerows(clean)
        ws = book.create_sheet(name[:31])
        ws.append(headers)
        for row in clean:
            ws.append(row)
    if "xlsx" in formats:
        book.save(output / "results.xlsx")
