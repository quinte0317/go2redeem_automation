"""Persistencia de registros originales e historial de ejecuciones en SQLite.

La tabla antigua ``processed_records`` se conserva intacta por compatibilidad
con bases de datos creadas por versiones anteriores. Sus datos eran registros
sintéticos de prueba y no se migran como si fueran datos originales.
"""

import hashlib
import json
import sqlite3

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path


CURRENT_SCHEMA_VERSION = 2


@dataclass(frozen=True)
class BatchResult:
    execution_id: int
    new_records: list[dict[str, str]]
    skipped: int
    rejected_saved: int


@contextmanager
def get_connection(database_path: Path):
    """Abre una conexión SQLite y garantiza commit/rollback/cierre."""
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path, timeout=30)

    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database(database_path: Path) -> None:
    """Crea el esquema nuevo sin borrar las tablas históricas existentes."""
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    with get_connection(database_path) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                received INTEGER NOT NULL,
                valid INTEGER NOT NULL,
                rejected INTEGER NOT NULL,
                new_records INTEGER NOT NULL,
                skipped INTEGER NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        applied_v1 = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version = 1"
        ).fetchone()

        if not applied_v1:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS original_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_hash TEXT NOT NULL UNIQUE,
                    record_json TEXT NOT NULL,
                    execution_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (execution_id) REFERENCES executions(id)
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS rejected_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    execution_id INTEGER NOT NULL,
                    source_line INTEGER NOT NULL,
                    record_json TEXT NOT NULL,
                    errors_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (execution_id) REFERENCES executions(id)
                )
            """)
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_original_records_execution "
                "ON original_records(execution_id)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_rejected_records_execution "
                "ON rejected_records(execution_id)"
            )
            connection.execute("INSERT INTO schema_migrations(version) VALUES (1)")

        applied_v2 = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version = 2"
        ).fetchone()
        if not applied_v2:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS source_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sha256 TEXT NOT NULL UNIQUE,
                    original_filename TEXT NOT NULL,
                    archived_path TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    first_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    times_seen INTEGER NOT NULL DEFAULT 1
                )
            """)
            execution_columns = {
                row[1] for row in connection.execute("PRAGMA table_info(executions)")
            }
            if "source_file_id" not in execution_columns:
                connection.execute(
                    "ALTER TABLE executions ADD COLUMN source_file_id INTEGER "
                    "REFERENCES source_files(id)"
                )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_executions_source_file "
                "ON executions(source_file_id)"
            )
            connection.execute("INSERT INTO schema_migrations(version) VALUES (2)")


def calculate_record_hash(record: dict[str, str]) -> str:
    """Calcula SHA-256 de todos los campos del registro original."""
    normalized_record = {
        str(key).strip(): str(value).strip()
        for key, value in record.items()
    }
    serialized = json.dumps(
        normalized_record,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()



def register_source_file(
    database_path: Path,
    sha256_hash: str,
    original_filename: str,
    archived_path: Path,
    size_bytes: int,
) -> tuple[int, bool]:
    """Registra el archivo por contenido. Devuelve (id, ya_existia)."""
    if len(sha256_hash) != 64 or any(c not in "0123456789abcdef" for c in sha256_hash.lower()):
        raise ValueError("El hash SHA-256 no tiene un formato válido.")
    if size_bytes < 0:
        raise ValueError("size_bytes no puede ser negativo.")

    with get_connection(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            "SELECT id FROM source_files WHERE sha256 = ?", (sha256_hash.lower(),)
        ).fetchone()
        if existing:
            connection.execute(
                """UPDATE source_files
                   SET last_seen_at = CURRENT_TIMESTAMP, times_seen = times_seen + 1
                   WHERE id = ?""",
                (existing[0],),
            )
            return int(existing[0]), True

        cursor = connection.execute(
            """INSERT INTO source_files
               (sha256, original_filename, archived_path, size_bytes)
               VALUES (?, ?, ?, ?)""",
            (sha256_hash.lower(), original_filename, str(Path(archived_path)), size_bytes),
        )
        return int(cursor.lastrowid), False


def process_batch(
    database_path: Path,
    received: int,
    valid_records: list[dict[str, str]],
    rejected_records: list[dict],
    source_file_id: int | None = None,
) -> BatchResult:
    """Guarda una ejecución, los registros originales nuevos y los rechazados.

    La detección persistente identifica filas idénticas en todos sus campos.
    No declara que email o documento sean identificadores únicos entre
    ejecuciones: esa regla debe confirmarse con el negocio antes de aplicarla.
    """
    if received < 0:
        raise ValueError("received no puede ser negativo.")

    new_records: list[dict[str, str]] = []
    skipped = 0

    with get_connection(database_path) as connection:
        connection.execute("BEGIN IMMEDIATE")

        cursor = connection.execute(
            """INSERT INTO executions
               (received, valid, rejected, new_records, skipped, source_file_id)
               VALUES (?, ?, ?, 0, 0, ?)""",
            (received, len(valid_records), len(rejected_records), source_file_id),
        )
        execution_id = int(cursor.lastrowid)

        seen_hashes: set[str] = set()
        for record in valid_records:
            record_hash = calculate_record_hash(record)
            if record_hash in seen_hashes:
                skipped += 1
                continue
            seen_hashes.add(record_hash)

            existing = connection.execute(
                "SELECT 1 FROM original_records WHERE source_hash = ?",
                (record_hash,),
            ).fetchone()
            if existing:
                skipped += 1
                continue

            record_json = json.dumps(
                record,
                ensure_ascii=False,
                sort_keys=True,
            )
            connection.execute(
                """INSERT INTO original_records
                   (source_hash, record_json, execution_id)
                   VALUES (?, ?, ?)""",
                (record_hash, record_json, execution_id),
            )
            new_records.append(record.copy())

        for rejected in rejected_records:
            connection.execute(
                """INSERT INTO rejected_records
                   (execution_id, source_line, record_json, errors_json)
                   VALUES (?, ?, ?, ?)""",
                (
                    execution_id,
                    int(rejected["line"]),
                    json.dumps(rejected["record"], ensure_ascii=False),
                    json.dumps(rejected["errors"], ensure_ascii=False),
                ),
            )

        connection.execute(
            """UPDATE executions
               SET new_records = ?, skipped = ?
               WHERE id = ?""",
            (len(new_records), skipped, execution_id),
        )

    return BatchResult(
        execution_id=execution_id,
        new_records=new_records,
        skipped=skipped,
        rejected_saved=len(rejected_records),
    )


def get_all_original_records(database_path: Path) -> list[dict[str, str]]:
    """Devuelve el histórico de registros originales, sin transformaciones."""
    with get_connection(database_path) as connection:
        rows = connection.execute(
            "SELECT record_json FROM original_records ORDER BY id ASC"
        ).fetchall()
    return [json.loads(row[0]) for row in rows]


def get_rejected_records_for_execution(
    database_path: Path,
    execution_id: int,
) -> list[dict]:
    """Recupera los rechazados persistidos de una ejecución concreta."""
    with get_connection(database_path) as connection:
        rows = connection.execute(
            """SELECT source_line, record_json, errors_json
               FROM rejected_records
               WHERE execution_id = ?
               ORDER BY source_line ASC, id ASC""",
            (execution_id,),
        ).fetchall()

    return [
        {
            "line": row[0],
            "record": json.loads(row[1]),
            "errors": json.loads(row[2]),
        }
        for row in rows
    ]
