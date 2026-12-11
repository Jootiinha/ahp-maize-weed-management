"""Adaptador HTTP local; validação, versionamento e AHP pertencem ao domínio."""

import json
import tempfile
import uuid
import sqlite3
import copy
from zipfile import BadZipFile
from pathlib import Path
from xml.etree.ElementTree import ParseError

from flask import Flask, Response, abort, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from openpyxl.utils.exceptions import InvalidFileException

from .config import ROOT
from .definition import load_definition, parse_definition, compile_definition
from .storage import StudyStore, ConflictError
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


def create_app(
    data_directory=None, definition_path=None, workbook_path=None, *, database_path=None
):
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024
    library = Path(data_directory) if data_directory is not None else ROOT / "data/scenarios"
    # A supplied path remains an optional legacy template, never a requirement.
    definition_path = Path(definition_path) if definition_path is not None else None
    store = StudyStore(
        database_path
        or (
            library / "studies.sqlite3"
            if data_directory is not None
            else ROOT / "data/studies.sqlite3"
        )
    )
    migration_warnings = store.migrate_legacy(library)
    app.extensions["study_store"] = store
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

    @app.errorhandler(ConflictError)
    def conflict(exc):
        return jsonify(error=str(exc)), 409

    @app.errorhandler(sqlite3.Error)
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
        studies, saved = store.listing()
        return jsonify(
            definition=load_definition(definition_path) if definition_path else None,
            studies=studies,
            setups=store.setups(),
            saved=saved,
            workbook_available=workbook_path.is_file(),
            warnings=migration_warnings,
        )

    @app.get("/api/backup")
    def backup():
        return Response(
            scenarios.encode(store.backup()),
            mimetype="application/json",
            headers={"Content-Disposition": 'attachment; filename="biblioteca-ahp.ahp-backup.json"'},
        )

    @app.post("/api/restore")
    def restore():
        upload = request.files.get("file")
        if not upload or not upload.filename:
            raise ValueError("Selecione um backup completo da biblioteca")
        try:
            content = json.loads(upload.read().decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Arquivo de backup inválido; use o JSON completo baixado pelo portal") from exc

        def validate_edits(document, edits):
            allowed = {
                "questions", "performance", "weights", "limits", "mode", "name", "reason",
                "answers", "provenance", "documentary_reviews", "collection_state", "dirty",
            }
            if set(edits) - allowed:
                raise ValueError("Campos de edição desconhecidos")
            config = scenarios.configuration(document)
            defaults = {
                "document": document, "storage": None,
                "questions": [question_rows(document, i) for i in range(len(config["participants"]))],
                "performance": document["data"]["performance"], "weights": document["weights"],
                "limits": config["eligibility"], "mode": document["mode"],
                "name": document["name"], "reason": document["reason"],
                "answers": document["data"].get("collection_answers", {}),
            }
            draft({**defaults, **edits})
            progress = edits.get("collection_state", {})
            if not isinstance(progress, dict):
                raise ValueError("Progresso de coleta inválido")
            sizes = {
                "participant": len(config["participants"]), "question": len(config["question_specs"]),
                "indicator": len(config["indicators"]), "context": len(config["definition"].get("questions", [])),
            }
            for field, size in sizes.items():
                if field in progress and (
                    type(progress[field]) is not int or not 0 <= progress[field] < max(1, size)
                ):
                    raise ValueError("Progresso de coleta fora dos limites")
            if "step" in progress and progress["step"] not in {"context", "indicators", "comparisons", "review"}:
                raise ValueError("Etapa de coleta inválida")

        try:
            counts = store.restore_backup(content, validate_edits)
        except sqlite3.IntegrityError as exc:
            raise ValueError("Backup com registros ou vínculos inválidos; nenhum dado foi restaurado") from exc
        return jsonify(restored=counts)

    def workspace_snapshot(workspace):
        snapshot = present(workspace["document"])
        snapshot.update(storage=workspace["storage"], edit=workspace["edit"])
        return snapshot

    def persisted(document, body=None):
        body = body or {}
        if body.get("storage"):
            workspace = store.finalize(body["storage"], body["document"]["id"], document)
        else:
            store.save_version(document)
            workspace = store.register(document)
        return workspace_snapshot(workspace)

    def base_document(body):
        if not body.get("storage"):
            return scenarios.decode(scenarios.encode(body["document"]))
        workspace = store.workspace(body["storage"]["workspace_id"])
        if workspace["document"]["id"] != body["document"]["id"]:
            raise ConflictError("A versão do estudo mudou; reabra o estudo antes de continuar")
        return workspace["document"]

    @app.get("/api/studies/<identifier>")
    def open_study(identifier):
        try:
            workspace = store.workspace(str(uuid.UUID(identifier)))
        except (ValueError, KeyError):
            abort(404)
        return jsonify(workspace_snapshot(workspace))

    @app.post("/api/setup")
    def save_setup():
        body = request.get_json()
        return jsonify(setup=store.save_setup(body["payload"], body.get("setup")))

    @app.post("/api/delete")
    def delete_item():
        body = request.get_json() or {}
        try:
            identifier = str(uuid.UUID(body.get("id", "")))
        except (ValueError, AttributeError, TypeError):
            abort(404)
        try:
            removed = store.delete(body.get("kind"), identifier, body.get("updated_utc"))
        except KeyError:
            abort(404, "Item não encontrado; atualize a lista de cenários")
        return jsonify(deleted=removed)

    @app.get("/api/setups/<identifier>")
    def get_setup(identifier):
        try:
            return jsonify(store.setup(str(uuid.UUID(identifier))))
        except (ValueError, KeyError):
            abort(404)

    @app.post("/api/new")
    def new():
        body = request.get_json() or {}
        definition = body.get("definition")
        if definition is None:
            if definition_path is None:
                raise ValueError(
                    "Cadastre o estudo e envie sua definição antes de iniciar a coleta"
                )
            definition = load_definition(definition_path)
        compile_definition(definition)
        doc = scenarios.new_study(definition, "cadastro-do-estudo.json")
        doc["reason"] = "Estudo cadastrado no sistema"
        return jsonify(workspace_snapshot(store.register(doc, body.get("setup"))))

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
        return jsonify(workspace_snapshot(store.register(doc)))

    @app.get("/api/scenarios/<identifier>")
    def open_saved(identifier):
        try:
            canonical = str(uuid.UUID(identifier))
        except ValueError:
            abort(404)
        try:
            doc = store.version(canonical)
        except KeyError:
            abort(404)
        return jsonify(workspace_snapshot(store.register(doc)))

    @app.post("/api/calculate")
    def calculate():
        body = request.get_json()
        base = base_document(body)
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
        return jsonify(persisted(doc, body))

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
        base = base_document(body)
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

    @app.post("/api/autosave")
    def autosave():
        body = request.get_json()
        if not body.get("storage"):
            raise ValueError("Abra ou cadastre um estudo antes do salvamento automático")
        # Validate a partial collection; an autosave never runs the numerical engine.
        partial = dict(body, name=body.get("name", "").strip() or body["document"]["name"])
        draft(partial)
        fields = [
            "questions",
            "performance",
            "weights",
            "limits",
            "mode",
            "name",
            "reason",
            "answers",
            "provenance",
            "documentary_reviews",
            "collection_state",
            "dirty",
        ]
        edits = {key: copy.deepcopy(body[key]) for key in fields if key in body}
        storage = store.autosave(body["storage"], body["document"]["id"], edits)
        return jsonify(storage=storage, saved=True)

    @app.post("/api/draft")
    def save_draft():
        body = request.get_json()
        doc = draft(body)
        return jsonify(persisted(doc, body))

    @app.post("/api/participants")
    def participants():
        body = request.get_json()
        base = draft(body) if body.get("dirty") else base_document(body)
        doc = scenarios.update_participants(
            base,
            body.get("definition")
            or (
                load_definition(definition_path)
                if definition_path
                else scenarios.configuration(base)["definition"]
            ),
            body["roster_reason"],
        )
        if body.get("dirty"):
            store.save_version(base)
        return jsonify(persisted(doc, body))

    @app.post("/api/collection-definition")
    def collection_definition():
        body = request.get_json()
        base = draft(body) if body.get("dirty") else base_document(body)
        doc = scenarios.update_collection_definition(
            base,
            body.get("definition")
            or (
                load_definition(definition_path)
                if definition_path
                else scenarios.configuration(base)["definition"]
            ),
            body["collection_reason"],
        )
        store.save_version(base)
        return jsonify(persisted(doc, body))

    @app.post("/api/save")
    def save():
        doc = scenarios.decode(scenarios.encode(request.get_json()["document"]))
        store.save_version(doc)
        return jsonify(id=doc["id"], saved=True)

    return app
