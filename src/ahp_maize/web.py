"""Adaptador HTTP local; validação, versionamento e AHP pertencem ao domínio."""

import json
import tempfile
import uuid
from zipfile import BadZipFile
from pathlib import Path
from xml.etree.ElementTree import ParseError

from flask import Flask, abort, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from openpyxl.utils.exceptions import InvalidFileException

from .config import ROOT
from .definition import load_definition, parse_definition
from .questionnaire import parse_questions, question_rows
from . import scenarios
from .validation import number
from .provenance import source_entries, review_rows


def present(document):
    """Snapshot para a tela, incluindo todas as questões e resultados calculados."""
    config = scenarios.configuration(document)
    result = None if document.get("draft") else scenarios.calculate(document)
    return json.loads(
        scenarios.encode(
            {
                "document": document,
                "config": {
                    key: config[key]
                    for key in [
                        "definition",
                        "participant_ids",
                        "participants",
                        "alternatives",
                        "criteria",
                        "indicators",
                        "question_specs",
                        "preference_count",
                        "consistency_limit",
                        "eligibility",
                        "matrix_layout",
                        "provenance",
                    ]
                },
                "questions": [
                    question_rows(
                        document, i, reasons=document.get("question_reasons", {}).get(str(i))
                    )
                    for i in range(len(config["participants"]))
                ],
                "result": result,
                "sources": source_entries(document["data"], config),
                "documentary_reviews": review_rows(document["data"]),
            }
        )
    )


def submitted(body, base):
    config = scenarios.configuration(base)
    rows = body.get("questions")
    if not isinstance(rows, list) or len(rows) != len(config["participants"]):
        raise ValueError("Envie o questionário de cada participante")
    judgments, reasons = [], {}
    for i, values in enumerate(rows):
        parsed, notes = parse_questions(values, config["question_specs"], allow_incomplete=True)
        judgments.append(parsed)
        reasons[str(i)] = notes
    return judgments, reasons


def create_app(data_directory=None, definition_path=None, workbook_path=None):
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024
    library = Path(data_directory) if data_directory is not None else ROOT / "data/scenarios"
    definition_path = Path(definition_path or ROOT / "questionario.yaml")
    workbook_path = Path(workbook_path or ROOT / "Coleta AHP.xlsm")
    assets = ROOT / "web"

    @app.before_request
    def local_requests():
        if request.method == "POST" and request.headers.get("X-AHP-Client") != "web":
            abort(403, "Requisição inválida: cabeçalho da aplicação ausente")
        origin = request.headers.get("Origin")
        if origin and origin != request.host_url.rstrip("/"):
            abort(403, "Origem não autorizada")

    @app.after_request
    def headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'"
        )
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return jsonify(error=exc.description), exc.code

    @app.errorhandler(ValueError)
    @app.errorhandler(TypeError)
    @app.errorhandler(KeyError)
    @app.errorhandler(IndexError)
    @app.errorhandler(AttributeError)
    def invalid_input(exc):
        return jsonify(error=str(exc) or "Dados inválidos"), 400

    @app.errorhandler(OSError)
    def storage_error(exc):
        app.logger.error("Falha de leitura/gravação local: %s", exc)
        return jsonify(
            error="Não foi possível acessar o arquivo local; confira as permissões e o espaço em disco"
        ), 500

    @app.get("/")
    def index():
        return send_from_directory(assets, "index.html")

    @app.get("/assets/<path:filename>")
    def asset(filename):
        return send_from_directory(assets, filename)

    @app.get("/api/bootstrap")
    def bootstrap():
        saved, warnings = [], []
        for path in scenarios.read_saved(library):
            try:
                doc = scenarios.decode(path.read_text(encoding="utf-8"))
                saved.append(
                    {key: doc.get(key) for key in ["id", "name", "created_utc", "draft", "mode"]}
                )
            except (ValueError, OSError) as exc:
                warnings.append(f"Versão {path.name} não pôde ser aberta: {exc}")
        return jsonify(
            definition=load_definition(definition_path),
            saved=saved,
            workbook_available=workbook_path.is_file(),
            warnings=warnings,
        )

    @app.post("/api/new")
    def new():
        return jsonify(present(scenarios.new_study(load_definition(definition_path))))

    @app.post("/api/import")
    def import_source():
        if request.is_json and request.get_json().get("project"):
            if not workbook_path.is_file():
                raise ValueError("Planilha do projeto não encontrada; envie um arquivo")
            doc = scenarios.import_workbook(workbook_path)
        else:
            upload = request.files.get("file")
            if not upload or not upload.filename:
                raise ValueError("Selecione um arquivo YAML, JSON, XLSX ou XLSM")
            suffix = Path(upload.filename).suffix.lower()
            if suffix == ".json":
                doc = scenarios.decode(upload.read().decode("utf-8-sig"))
            elif suffix in {".yaml", ".yml"}:
                doc = scenarios.new_study(
                    parse_definition(upload.read().decode("utf-8-sig")), Path(upload.filename).name
                )
            elif suffix in {".xlsx", ".xlsm"}:
                with tempfile.TemporaryDirectory(prefix="ahp-import-") as temporary:
                    path = Path(temporary) / ("coleta" + suffix)
                    upload.save(path)
                    try:
                        doc = scenarios.import_workbook(path)
                    except (OSError, KeyError, BadZipFile, ParseError, InvalidFileException) as exc:
                        raise ValueError(f"Não foi possível ler a planilha: {exc}") from exc
                    doc["source"]["filename"] = Path(upload.filename).name
            else:
                raise ValueError("Formato não suportado; use YAML, JSON, XLSX ou XLSM")
        return jsonify(present(doc))

    @app.get("/api/scenarios/<identifier>")
    def open_saved(identifier):
        try:
            canonical = str(uuid.UUID(identifier))
        except ValueError:
            abort(404)
        path = library / f"{canonical}.json"
        if not path.is_file():
            abort(404)
        return jsonify(present(scenarios.decode(path.read_text(encoding="utf-8"))))

    @app.post("/api/calculate")
    def calculate():
        body = request.get_json()
        base = scenarios.decode(scenarios.encode(body["document"]))
        validate_controls(body, base)
        judgments, reasons = submitted(body, base)
        doc = scenarios.revise(
            base,
            body["performance"],
            judgments,
            body["weights"],
            body["limits"],
            body["mode"],
            body["name"],
            body["reason"],
            reasons,
            body["answers"],
            body.get("provenance"),
            body.get("documentary_reviews"),
        )
        return jsonify(present(doc))

    def validate_controls(body, base):
        weights = [number(v, "Peso do participante") for v in body["weights"]]
        if (
            len(weights) != len(base["data"]["judgments"])
            or any(v < 0 for v in weights)
            or sum(weights) <= 0
        ):
            raise ValueError("Pesos dos participantes inválidos")
        if body["mode"] not in {"recorded", "computed"}:
            raise ValueError("Modo inválido")
        limits = {k: number(v, k) for k, v in body["limits"].items()}
        if set(limits) != set(scenarios.configuration(base)["eligibility"]):
            raise ValueError("Limites incompatíveis com a definição do estudo")
        if any(not 0 <= v <= 100 for v in limits.values()):
            raise ValueError("Limites devem estar entre 0 e 100")
        return weights, limits

    def draft(body):
        base = scenarios.decode(scenarios.encode(body["document"]))
        weights, limits = validate_controls(body, base)
        judgments, reasons = submitted(body, base)
        doc = scenarios.draft_revision(
            base,
            judgments,
            body["answers"],
            reasons,
            body["performance"],
            body.get("provenance"),
            body.get("documentary_reviews"),
        )
        doc.update(weights=weights, mode=body["mode"], name=body["name"].strip())
        doc["data"]["study"]["eligibility"] = limits
        if body["reason"].strip():
            doc["reason"] = body["reason"].strip()
        return scenarios.decode(scenarios.encode(doc))

    @app.post("/api/draft")
    def save_draft():
        doc = draft(request.get_json())
        scenarios.save(doc, library)
        return jsonify(present(doc))

    @app.post("/api/participants")
    def participants():
        body = request.get_json()
        base = (
            draft(body)
            if body.get("dirty")
            else scenarios.decode(scenarios.encode(body["document"]))
        )
        doc = scenarios.update_participants(
            base, load_definition(definition_path), body["roster_reason"]
        )
        if body.get("dirty"):
            scenarios.save(base, library)
        scenarios.save(doc, library)
        return jsonify(present(doc))

    @app.post("/api/collection-definition")
    def collection_definition():
        body = request.get_json()
        base = (
            draft(body)
            if body.get("dirty")
            else scenarios.decode(scenarios.encode(body["document"]))
        )
        doc = scenarios.update_collection_definition(
            base, load_definition(definition_path), body["collection_reason"]
        )
        scenarios.save(base, library)
        scenarios.save(doc, library)
        return jsonify(present(doc))

    @app.post("/api/save")
    def save():
        doc = scenarios.decode(scenarios.encode(request.get_json()["document"]))
        scenarios.save(doc, library)
        return jsonify(id=doc["id"], saved=True)

    return app
