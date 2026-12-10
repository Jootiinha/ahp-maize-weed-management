"""Servidor local da interface web, com o motor científico compartilhado."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from ahp_maize.web import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8501, debug=False)
