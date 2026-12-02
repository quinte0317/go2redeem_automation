import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from browser.downloader import download_from_click


class FakeDownload:
    def __init__(self, filename, content):
        self.suggested_filename = filename
        self.content = content

    def save_as(self, path):
        Path(path).write_bytes(self.content)


class FakeDownloadInfo:
    def __init__(self, download):
        self.value = download


class FakeExpectDownload:
    def __init__(self, download):
        self.info = FakeDownloadInfo(download)

    def __enter__(self):
        return self.info

    def __exit__(self, exc_type, exc_value, traceback):
        return False


class FakePage:
    def __init__(self, download):
        self.download = download
        self.requested_timeout = None

    def expect_download(self, timeout):
        self.requested_timeout = timeout
        return FakeExpectDownload(self.download)


class FakeClickTarget:
    def __init__(self):
        self.clicked = False

    def click(self):
        self.clicked = True


class TestDownloader(unittest.TestCase):
    def test_downloads_txt_and_returns_metadata(self):
        with tempfile.TemporaryDirectory() as temporary:
            page = FakePage(FakeDownload("clientes.txt", b"Nombre,Email\nAna,ana@example.com\n"))
            target = FakeClickTarget()
            result = download_from_click(page, target, Path(temporary))
            self.assertTrue(target.clicked)
            self.assertEqual(result.path.name, "clientes.txt")
            self.assertEqual(result.path.read_bytes(), b"Nombre,Email\nAna,ana@example.com\n")
            self.assertGreater(result.size_bytes, 0)
            self.assertEqual(page.requested_timeout, 60_000)

    def test_existing_filename_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / "clientes.txt").write_text("anterior", encoding="utf-8")
            page = FakePage(FakeDownload("clientes.txt", b"nuevo"))
            result = download_from_click(page, FakeClickTarget(), directory)
            self.assertEqual(result.path.name, "clientes_001.txt")
            self.assertEqual((directory / "clientes.txt").read_text(encoding="utf-8"), "anterior")

    def test_wrong_extension_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            page = FakePage(FakeDownload("clientes.csv", b"a,b"))
            with self.assertRaises(ValueError):
                download_from_click(page, FakeClickTarget(), Path(temporary))
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_empty_download_is_rejected_and_temporary_file_removed(self):
        with tempfile.TemporaryDirectory() as temporary:
            page = FakePage(FakeDownload("vacio.txt", b""))
            with self.assertRaises(ValueError):
                download_from_click(page, FakeClickTarget(), Path(temporary))
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_invalid_extension_argument_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            page = FakePage(FakeDownload("clientes.txt", b"ok"))
            with self.assertRaises(ValueError):
                download_from_click(page, FakeClickTarget(), Path(temporary), expected_extension="txt")


if __name__ == "__main__":
    unittest.main()
