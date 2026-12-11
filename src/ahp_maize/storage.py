"""SQLite local: versões imutáveis e áreas de coleta com revisão otimista."""

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import scenarios

BACKUP_TABLES = ("studies", "versions", "workspaces", "setup_drafts", "deleted_documents")


class ConflictError(ValueError):
    """Uma edição concorrente precisa ser recuperada antes de continuar."""


def now():
    return datetime.now(timezone.utc).isoformat()


class StudyStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > 3:
                raise ValueError("Banco criado por uma versão mais recente do sistema")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS studies (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, created_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS versions (
                    id TEXT PRIMARY KEY, study_id TEXT NOT NULL REFERENCES studies(id),
                    document TEXT NOT NULL, created_utc TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS workspaces (
                    id TEXT PRIMARY KEY, study_id TEXT NOT NULL REFERENCES studies(id),
                    base_id TEXT NOT NULL, document TEXT NOT NULL, edits TEXT,
                    revision INTEGER NOT NULL DEFAULT 0, updated_utc TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS workspaces_base ON workspaces(base_id);
                CREATE INDEX IF NOT EXISTS versions_study ON versions(study_id);
                CREATE TABLE IF NOT EXISTS setup_drafts (
                    id TEXT PRIMARY KEY, payload TEXT NOT NULL, revision INTEGER NOT NULL,
                    updated_utc TEXT NOT NULL, workspace_id TEXT REFERENCES workspaces(id)
                );
                CREATE TABLE IF NOT EXISTS deleted_documents (
                    id TEXT PRIMARY KEY, deleted_utc TEXT NOT NULL
                );
                PRAGMA user_version=3;
            """)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def backup(self):
        """Snapshot transacional, inclusive edições no WAL e cadastros incompletos."""
        with self.connection() as db:
            db.execute("BEGIN")
            return {
                "format": "ahp-library-backup",
                "version": 1,
                "schema_version": db.execute("PRAGMA user_version").fetchone()[0],
                "created_utc": now(),
                "tables": {
                    table: [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY id")]
                    for table in BACKUP_TABLES
                },
            }

    def restore_backup(self, backup, validate_edits):
        """Acrescenta uma biblioteca sem substituir registros; qualquer conflito faz rollback."""
        if (
            not isinstance(backup, dict)
            or backup.get("format") != "ahp-library-backup"
            or type(backup.get("version")) is not int
            or backup["version"] != 1
            or type(backup.get("schema_version")) is not int
            or backup["schema_version"] != 3
            or not isinstance(backup.get("tables"), dict)
            or set(backup["tables"]) != set(BACKUP_TABLES)
        ):
            raise ValueError("Backup inválido ou incompatível; selecione um backup completo do portal")
        counts = {table: 0 for table in BACKUP_TABLES}
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            for table in BACKUP_TABLES:
                rows = backup["tables"][table]
                if not isinstance(rows, list):
                    raise ValueError("Tabela de backup inválida")
                columns = [r["name"] for r in db.execute(f"PRAGMA table_info({table})")]
                seen = set()
                for row in rows:
                    if not isinstance(row, dict) or set(row) != set(columns):
                        raise ValueError(f"Registro de backup inválido: {table}")
                    try:
                        for field in ["id", "study_id", "base_id", "workspace_id"]:
                            if field in row and row[field] is not None:
                                if str(uuid.UUID(row[field])) != row[field]:
                                    raise ValueError("Identificador inválido")
                        for field in ["created_utc", "updated_utc", "deleted_utc"]:
                            if field in row and not datetime.fromisoformat(row[field]).tzinfo:
                                raise ValueError("Data sem fuso")
                        if "revision" in row and (
                            type(row["revision"]) is not int or row["revision"] < 0
                        ):
                            raise ValueError("Revisão inválida")
                        if table == "studies" and (
                            not isinstance(row["title"], str) or not row["title"].strip()
                        ):
                            raise ValueError("Título inválido")
                        if table in {"versions", "workspaces"}:
                            doc = scenarios.decode(row["document"])
                            expected = row["base_id"] if table == "workspaces" else row["id"]
                            if doc["id"] != expected:
                                raise ValueError("Documento com identificador diferente")
                            self._check_deleted(db, doc["id"])
                            if table == "workspaces" and row["edits"] is not None:
                                edits = json.loads(row["edits"])
                                if not isinstance(edits, dict):
                                    raise ValueError("Edições inválidas")
                                validate_edits(doc, edits)
                        if table == "setup_drafts" and not isinstance(json.loads(row["payload"]), dict):
                            raise ValueError("Cadastro inválido")
                    except ConflictError:
                        raise
                    except (ValueError, TypeError, KeyError, AttributeError) as exc:
                        raise ValueError(f"Registro inválido no backup ({table}): {exc}") from exc
                    if row["id"] in seen:
                        raise ValueError(f"Identificador duplicado no backup: {table}")
                    seen.add(row["id"])
                    existing = db.execute(f"SELECT * FROM {table} WHERE id=?", (row["id"],)).fetchone()
                    if existing:
                        # JSON equivalent documents do not depend on indentation/key order.
                        old = dict(existing)
                        for field in ["document", "edits", "payload"]:
                            if field in row and row[field] is not None and old[field] is not None:
                                old[field] = json.loads(old[field])
                        incoming = dict(row)
                        for field in ["document", "edits", "payload"]:
                            if field in incoming and incoming[field] is not None:
                                incoming[field] = json.loads(incoming[field])
                        if old != incoming:
                            raise ConflictError(
                                "O backup contém um registro que já foi alterado neste computador. "
                                "Nada foi restaurado e os dados atuais foram preservados."
                            )
                        continue
                    db.execute(
                        f"INSERT INTO {table} ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})",
                        [row[c] for c in columns],
                    )
                    counts[table] += 1
            if db.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Backup com vínculos incompletos")
            if db.execute(
                "SELECT 1 FROM deleted_documents d WHERE EXISTS (SELECT 1 FROM versions v WHERE v.id=d.id) "
                "OR EXISTS (SELECT 1 FROM workspaces w WHERE w.base_id=d.id)"
            ).fetchone():
                raise ConflictError("O backup conflita com uma exclusão; nenhum dado foi restaurado")
        return counts

    def _study(self, db, document):
        self._check_deleted(db, document["id"])
        existing = db.execute(
            "SELECT study_id FROM versions WHERE id=?", (document["id"],)
        ).fetchone()
        ancestors = document.get("history", [])
        sid = (
            existing[0]
            if existing
            else (ancestors[0]["id"] if ancestors else document.get("parent_id") or document["id"])
        )
        title = document["data"].get("definition", {}).get("title", document["name"])
        db.execute(
            "INSERT OR IGNORE INTO studies VALUES (?,?,?)", (sid, title, document["created_utc"])
        )
        return sid

    def _version(self, db, document, sid):
        self._check_deleted(db, document["id"])
        encoded = scenarios.encode(document)
        existing = db.execute(
            "SELECT document FROM versions WHERE id=?", (document["id"],)
        ).fetchone()
        if existing:
            if json.loads(existing[0]) != document:
                raise ValueError("Revisão já existe com conteúdo diferente; crie outra versão")
        else:
            db.execute(
                "INSERT INTO versions VALUES (?,?,?,?)",
                (document["id"], sid, encoded, document["created_utc"]),
            )

    def save_version(self, document):
        document = scenarios.decode(scenarios.encode(document))
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            sid = self._study(db, document)
            self._version(db, document, sid)
        return document["id"]

    def _check_deleted(self, db, identifier):
        if db.execute("SELECT 1 FROM deleted_documents WHERE id=?", (identifier,)).fetchone():
            raise ConflictError("Este cenário ou versão foi excluído; atualize a lista de cenários")

    def delete(self, kind, identifier, updated_utc):
        """Remove o item confirmado e seus dependentes em uma única transação."""
        tables = {"study": "workspaces", "version": "versions", "setup": "setup_drafts"}
        if kind not in tables:
            raise ValueError("Tipo de exclusão inválido")
        removed = {"workspaces": [], "versions": [], "setups": []}
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(f"SELECT * FROM {tables[kind]} WHERE id=?", (identifier,)).fetchone()
            if row is None:
                raise KeyError("Item não encontrado")
            timestamp = row["created_utc"] if kind == "version" else row["updated_utc"]
            if updated_utc != timestamp:
                raise ConflictError(
                    "O item foi alterado em outra aba; atualize a lista antes de excluir"
                )
            if kind == "setup":
                if row["workspace_id"]:
                    raise ConflictError("Este cadastro já criou um cenário; atualize a lista")
                db.execute("DELETE FROM setup_drafts WHERE id=?", (identifier,))
                removed["setups"] = [identifier]
            elif kind == "version":
                if db.execute("SELECT 1 FROM workspaces WHERE base_id=?", (identifier,)).fetchone():
                    raise ConflictError(
                        "Esta versão está aberta como cenário; exclua o cenário pela lista"
                    )
                db.execute(
                    "INSERT OR IGNORE INTO deleted_documents VALUES (?,?)", (identifier, now())
                )
                db.execute("DELETE FROM versions WHERE id=?", (identifier,))
                removed["versions"] = [identifier]
                db.execute(
                    "DELETE FROM studies WHERE id=? AND NOT EXISTS (SELECT 1 FROM versions WHERE study_id=?) "
                    "AND NOT EXISTS (SELECT 1 FROM workspaces WHERE study_id=?)",
                    (row["study_id"], row["study_id"], row["study_id"]),
                )
            else:
                sid = row["study_id"]
                workspaces = db.execute(
                    "SELECT id,base_id FROM workspaces WHERE study_id=?", (sid,)
                ).fetchall()
                removed["workspaces"] = [w["id"] for w in workspaces]
                removed["versions"] = [
                    r[0] for r in db.execute("SELECT id FROM versions WHERE study_id=?", (sid,))
                ]
                removed["setups"] = [
                    r[0]
                    for r in db.execute(
                        "SELECT id FROM setup_drafts WHERE workspace_id IN (SELECT id FROM workspaces WHERE study_id=?)",
                        (sid,),
                    )
                ]
                document_ids = set(removed["versions"]) | {w["base_id"] for w in workspaces}
                db.executemany(
                    "INSERT OR IGNORE INTO deleted_documents VALUES (?,?)",
                    [(i, now()) for i in document_ids],
                )
                db.execute(
                    "DELETE FROM setup_drafts WHERE workspace_id IN (SELECT id FROM workspaces WHERE study_id=?)",
                    (sid,),
                )
                db.execute("DELETE FROM workspaces WHERE study_id=?", (sid,))
                db.execute("DELETE FROM versions WHERE study_id=?", (sid,))
                db.execute("DELETE FROM studies WHERE id=?", (sid,))
        return removed

    def register(self, document, setup=None):
        document = scenarios.decode(scenarios.encode(document))
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if setup:
                row = db.execute("SELECT * FROM setup_drafts WHERE id=?", (setup["id"],)).fetchone()
                if row is None:
                    raise ValueError("Cadastro em andamento não encontrado")
                if row["workspace_id"]:
                    existing_workspace = self.workspace(row["workspace_id"])
                    if (
                        existing_workspace["document"]["data"]["definition"]
                        != document["data"]["definition"]
                    ):
                        raise ConflictError("Este cadastro já criou um estudo com outra definição")
                    return existing_workspace
                if row["revision"] != setup["revision"]:
                    raise ConflictError(
                        "O cadastro foi alterado em outra aba; recupere o cadastro salvo"
                    )
            existing = db.execute(
                "SELECT id FROM workspaces WHERE base_id=? ORDER BY updated_utc DESC LIMIT 1",
                (document["id"],),
            ).fetchone()
            if existing:
                wid = existing[0]
            else:
                sid = self._study(db, document)
                wid = str(uuid.uuid4())
                db.execute(
                    "INSERT INTO workspaces VALUES (?,?,?,?,NULL,0,?)",
                    (wid, sid, document["id"], scenarios.encode(document), now()),
                )
            if setup:
                db.execute("UPDATE setup_drafts SET workspace_id=? WHERE id=?", (wid, setup["id"]))
        return self.workspace(wid)

    def workspace(self, identifier):
        with self.connection() as db:
            row = db.execute("SELECT * FROM workspaces WHERE id=?", (identifier,)).fetchone()
        if row is None:
            raise KeyError("Estudo não encontrado")
        return {
            "document": scenarios.decode(row["document"]),
            "edit": json.loads(row["edits"]) if row["edits"] else None,
            "storage": {
                "workspace_id": row["id"],
                "study_id": row["study_id"],
                "revision": row["revision"],
                "updated_utc": row["updated_utc"],
            },
        }

    def version(self, identifier):
        with self.connection() as db:
            row = db.execute("SELECT document FROM versions WHERE id=?", (identifier,)).fetchone()
        if row is None:
            raise KeyError("Versão não encontrada")
        return scenarios.decode(row[0])

    def listing(self):
        with self.connection() as db:
            versions = db.execute(
                "SELECT document FROM versions ORDER BY created_utc DESC"
            ).fetchall()
            workspaces = db.execute(
                "SELECT w.*,s.title FROM workspaces w JOIN studies s ON s.id=w.study_id ORDER BY updated_utc DESC"
            ).fetchall()
        saved = [
            {key: doc.get(key) for key in ["id", "name", "created_utc", "draft", "mode"]}
            for doc in (json.loads(r[0]) for r in versions)
        ]
        studies = []
        for row in workspaces:
            doc = json.loads(row["document"])
            edit = json.loads(row["edits"]) if row["edits"] else None
            studies.append(
                dict(
                    id=row["id"],
                    study_id=row["study_id"],
                    title=row["title"],
                    name=(edit or {}).get("name") or doc["name"],
                    updated_utc=row["updated_utc"],
                    draft=bool((edit and edit.get("dirty", True)) or doc.get("draft")),
                    pending=bool(edit and edit.get("dirty", True)),
                    has_result=not doc.get("draft", False),
                    latest_version_id=doc["id"],
                )
            )
        return studies, saved

    def _check(self, db, storage, base_id):
        if not isinstance(storage.get("revision"), int) or isinstance(storage["revision"], bool):
            raise ValueError("Revisão de salvamento inválida")
        row = db.execute(
            "SELECT * FROM workspaces WHERE id=?", (storage["workspace_id"],)
        ).fetchone()
        if row is None:
            raise KeyError("Estudo não encontrado")
        if row["revision"] != storage["revision"] or row["base_id"] != base_id:
            raise ConflictError(
                "Este estudo foi alterado em outra aba. Suas edições locais foram preservadas; reabra o estudo para recuperar a versão do banco."
            )
        return row

    def autosave(self, storage, base_id, edits):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._check(db, storage, base_id)
            updated = now()
            db.execute(
                "UPDATE workspaces SET edits=?,revision=revision+1,updated_utc=? WHERE id=?",
                (scenarios.encode(edits), updated, row["id"]),
            )
        return dict(storage, revision=storage["revision"] + 1, updated_utc=updated)

    def finalize(self, storage, base_id, document):
        document = scenarios.decode(scenarios.encode(document))
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = self._check(db, storage, base_id)
            self._version(db, document, row["study_id"])
            db.execute(
                "UPDATE workspaces SET base_id=?,document=?,edits=NULL,revision=revision+1,updated_utc=? WHERE id=?",
                (document["id"], scenarios.encode(document), now(), row["id"]),
            )
        return self.workspace(row["id"])

    def migrate_legacy(self, directory):
        """Importação idempotente; os JSON originais nunca são alterados."""
        warnings = []
        latest = {}
        for path in sorted(Path(directory).glob("*.json")):
            try:
                doc = scenarios.decode(path.read_text(encoding="utf-8"))
                with self.connection() as db:
                    db.execute("BEGIN IMMEDIATE")
                    if db.execute(
                        "SELECT 1 FROM deleted_documents WHERE id=?", (doc["id"],)
                    ).fetchone():
                        continue
                    sid = self._study(db, doc)
                    self._version(db, doc, sid)
                if sid not in latest or doc["created_utc"] > latest[sid]["created_utc"]:
                    latest[sid] = doc
            except (ValueError, OSError, KeyError) as exc:
                warnings.append(f"Versão {path.name} não migrada: {exc}")
        for sid, doc in latest.items():
            with self.connection() as db:
                exists = db.execute("SELECT 1 FROM workspaces WHERE study_id=?", (sid,)).fetchone()
            if not exists:
                self.register(doc)
        return warnings

    def save_setup(self, payload, setup=None):
        if not isinstance(payload, dict):
            raise ValueError("Cadastro inválido")
        setup = setup or {"id": str(uuid.uuid4()), "revision": 0}
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM setup_drafts WHERE id=?", (setup["id"],)).fetchone()
            if row and (row["revision"] != setup["revision"] or row["workspace_id"]):
                raise ConflictError("Este cadastro foi atualizado em outra aba")
            if not row and setup["revision"] != 0:
                raise ConflictError("Cadastro não encontrado; recupere suas edições locais")
            revision = setup["revision"] + 1
            db.execute(
                "INSERT INTO setup_drafts VALUES (?,?,?,?,NULL) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,revision=excluded.revision,updated_utc=excluded.updated_utc",
                (setup["id"], scenarios.encode(payload), revision, now()),
            )
        return {"id": setup["id"], "revision": revision}

    def setup(self, identifier):
        with self.connection() as db:
            row = db.execute(
                "SELECT * FROM setup_drafts WHERE id=? AND workspace_id IS NULL", (identifier,)
            ).fetchone()
        if not row:
            raise KeyError("Cadastro não encontrado")
        return {
            "payload": json.loads(row["payload"]),
            "setup": {"id": row["id"], "revision": row["revision"]},
        }

    def setups(self):
        with self.connection() as db:
            rows = db.execute(
                "SELECT * FROM setup_drafts WHERE workspace_id IS NULL ORDER BY updated_utc DESC"
            ).fetchall()
        return [
            {
                "id": row["id"],
                "title": json.loads(row["payload"]).get("title") or "Cadastro sem título",
                "updated_utc": row["updated_utc"],
            }
            for row in rows
        ]
