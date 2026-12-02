
import sys
import sqlite3
import tempfile
import unittest
from pathlib import Path
from contextlib import closing

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from archive import archive_input_file, calculate_file_sha256
from database import initialize_database, register_source_file, process_batch


class TestArchive(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source = self.root / "entrada.txt"
        self.source.write_text(
            "Nombre,Email\nAna,ana@example.com\n",
            encoding="utf-8"
        )
        self.archive_dir = self.root / "archive"
        self.db = self.root / "automation.db"
        initialize_database(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def test_archive_preserves_exact_content_and_hash(self):
        archived = archive_input_file(self.source, self.archive_dir)

        self.assertTrue(archived.archived_path.exists())
        self.assertEqual(
            self.source.read_bytes(),
            archived.archived_path.read_bytes()
        )
        self.assertEqual(
            calculate_file_sha256(self.source),
            archived.sha256
        )

    def test_same_content_reuses_archive_path(self):
        first = archive_input_file(self.source, self.archive_dir)
        second = archive_input_file(self.source, self.archive_dir)

        self.assertEqual(first.archived_path, second.archived_path)

    def test_register_file_and_detect_seen_hash(self):
        archived = archive_input_file(self.source, self.archive_dir)

        first_id, existed_first = register_source_file(
            self.db,
            archived.sha256,
            archived.original_filename,
            archived.archived_path,
            archived.size_bytes,
        )

        second_id, existed_second = register_source_file(
            self.db,
            archived.sha256,
            archived.original_filename,
            archived.archived_path,
            archived.size_bytes,
        )

        self.assertEqual(first_id, second_id)
        self.assertFalse(existed_first)
        self.assertTrue(existed_second)

    def test_execution_links_to_source_file(self):
        archived = archive_input_file(self.source, self.archive_dir)

        source_id, _ = register_source_file(
            self.db,
            archived.sha256,
            archived.original_filename,
            archived.archived_path,
            archived.size_bytes,
        )

        result = process_batch(
            self.db,
            0,
            [],
            [],
            source_file_id=source_id
        )

        # closing garantiza que SQLite libere el archivo al terminar.
        with closing(sqlite3.connect(self.db)) as connection:
            row = connection.execute(
                "SELECT source_file_id FROM executions WHERE id = ?",
                (result.execution_id,),
            ).fetchone()

        self.assertIsNotNone(row)
        self.assertEqual(row[0], source_id)

    def test_missing_source_file_fails_clearly(self):
        with self.assertRaises(FileNotFoundError):
            archive_input_file(
                self.root / "missing.txt",
                self.archive_dir
            )


if __name__ == "__main__":
    unittest.main()
