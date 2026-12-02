import csv
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from database import (
    get_all_original_records,
    get_rejected_records_for_execution,
    initialize_database,
    process_batch,
)
from generator import generate_test_records
from reader import EXPECTED_COLUMNS, read_records
from validator import validate_records


def create_test_record() -> dict[str, str]:
    return {
        "Tipo de Acción": "1",
        "Estado usuario": "2",
        "Nombre": "Usuario",
        "Apellido": "Prueba",
        "Email": "usuario@example.com",
        "Número de Catalogo": "045",
        "Número Documento": "DOCUMENTO-PRUEBA-001",
        "Número Celular": "0000000000",
        "Dirección": "Calle Ficticia 123",
        "Ciudad": "Bogota",
        "País": "CO",
    }


class TestReader(unittest.TestCase):
    def test_read_records_correct_file(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            file_path = Path(temporary_directory) / "entrada.txt"
            with file_path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=EXPECTED_COLUMNS)
                writer.writeheader()
                writer.writerow(create_test_record())
            records = read_records(file_path)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["Nombre"], "Usuario")

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            read_records(Path("archivo_que_no_existe.txt"))


class TestValidator(unittest.TestCase):
    def test_valid_record(self):
        valid, rejected = validate_records([create_test_record()])
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(rejected), 0)

    def test_invalid_email(self):
        record = create_test_record()
        record["Email"] = "correo_incorrecto"
        valid, rejected = validate_records([record])
        self.assertEqual(len(valid), 0)
        self.assertEqual(len(rejected), 1)

    def test_duplicate_email_case_insensitive(self):
        first = create_test_record()
        second = create_test_record()
        second["Email"] = "USUARIO@example.com"
        second["Número Documento"] = "DOCUMENTO-PRUEBA-002"
        valid, rejected = validate_records([first, second])
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(rejected), 1)
        self.assertIn("correo", " ".join(rejected[0]["errors"]).lower())

    def test_invalid_first_row_does_not_reserve_email(self):
        invalid = create_test_record()
        invalid["Nombre"] = ""
        valid_record = create_test_record()
        valid_record["Número Documento"] = "DOCUMENTO-PRUEBA-002"
        valid, rejected = validate_records([invalid, valid_record])
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(rejected), 1)

    def test_duplicate_document(self):
        first = create_test_record()
        second = create_test_record()
        second["Email"] = "otro@example.com"
        valid, rejected = validate_records([first, second])
        self.assertEqual(len(valid), 1)
        self.assertEqual(len(rejected), 1)


class TestGenerator(unittest.TestCase):
    def test_generate_test_records_does_not_change_source(self):
        original = create_test_record()
        generated = generate_test_records([original], start_number=1)[0]
        self.assertEqual(generated["Email"], "equinteromrw01@example.com")
        self.assertEqual(generated["Número Documento"], "TEST-DOC-000001")
        self.assertEqual(original["Email"], "usuario@example.com")
        self.assertEqual(original["Número Documento"], "DOCUMENTO-PRUEBA-001")

    def test_generate_sequential_numbers(self):
        generated = generate_test_records(
            [create_test_record(), create_test_record()], start_number=5
        )
        self.assertEqual(generated[0]["Número Documento"], "TEST-DOC-000005")
        self.assertEqual(generated[1]["Número Documento"], "TEST-DOC-000006")


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "automation.db"
        initialize_database(self.database_path)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_store_original_record_unchanged(self):
        original = create_test_record()
        result = process_batch(self.database_path, 1, [original], [])
        history = get_all_original_records(self.database_path)
        self.assertEqual(result.execution_id, 1)
        self.assertEqual(result.new_records, [original])
        self.assertEqual(history, [original])
        self.assertEqual(history[0]["Email"], "usuario@example.com")
        self.assertEqual(history[0]["Número Documento"], "DOCUMENTO-PRUEBA-001")

    def test_exact_duplicate_across_executions_is_skipped(self):
        record = create_test_record()
        first = process_batch(self.database_path, 1, [record], [])
        second = process_batch(self.database_path, 1, [record], [])
        self.assertEqual(len(first.new_records), 1)
        self.assertEqual(len(second.new_records), 0)
        self.assertEqual(second.skipped, 1)
        self.assertEqual(len(get_all_original_records(self.database_path)), 1)

    def test_duplicate_inside_batch_is_skipped(self):
        record = create_test_record()
        result = process_batch(self.database_path, 2, [record, record.copy()], [])
        self.assertEqual(len(result.new_records), 1)
        self.assertEqual(result.skipped, 1)

    def test_changed_record_is_not_assumed_duplicate(self):
        first = create_test_record()
        second = create_test_record()
        second["Nombre"] = "Usuario Actualizado"
        result1 = process_batch(self.database_path, 1, [first], [])
        result2 = process_batch(self.database_path, 1, [second], [])
        self.assertEqual(len(result1.new_records), 1)
        self.assertEqual(len(result2.new_records), 1)

    def test_rejected_records_are_persisted_per_execution(self):
        rejected = [{
            "line": 2,
            "record": create_test_record(),
            "errors": ["Error de prueba"],
        }]
        result = process_batch(self.database_path, 1, [], rejected)
        saved = get_rejected_records_for_execution(
            self.database_path, result.execution_id
        )
        self.assertEqual(saved, rejected)

    def test_initialize_is_idempotent(self):
        initialize_database(self.database_path)
        initialize_database(self.database_path)
        self.assertEqual(len(get_all_original_records(self.database_path)), 0)

    def test_legacy_tables_and_rows_are_preserved(self):
        import sqlite3

        legacy_path = Path(self.temporary_directory.name) / "legacy.db"
        connection = sqlite3.connect(legacy_path)
        connection.executescript("""
            CREATE TABLE executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                received INTEGER NOT NULL,
                valid INTEGER NOT NULL,
                rejected INTEGER NOT NULL,
                new_records INTEGER NOT NULL,
                skipped INTEGER NOT NULL
            );
            CREATE TABLE processed_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_hash TEXT NOT NULL UNIQUE,
                sequence INTEGER NOT NULL UNIQUE,
                generated_email TEXT NOT NULL UNIQUE,
                test_document TEXT NOT NULL UNIQUE,
                record_json TEXT NOT NULL,
                execution_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            INSERT INTO executions(received, valid, rejected, new_records, skipped)
            VALUES (1, 1, 0, 1, 0);
            INSERT INTO processed_records(
                source_hash, sequence, generated_email, test_document,
                record_json, execution_id
            ) VALUES (
                'legacy-hash', 1, 'fake@example.com', 'TEST-DOC-000001',
                '{"Email":"fake@example.com"}', 1
            );
        """)
        connection.commit()
        connection.close()

        initialize_database(legacy_path)

        connection = sqlite3.connect(legacy_path)
        old_row = connection.execute(
            "SELECT generated_email FROM processed_records WHERE source_hash = 'legacy-hash'"
        ).fetchone()
        new_table = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='original_records'"
        ).fetchone()
        connection.close()

        self.assertEqual(old_row[0], "fake@example.com")
        self.assertIsNotNone(new_table)


if __name__ == "__main__":
    unittest.main()
