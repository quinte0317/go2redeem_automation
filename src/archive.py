"""Archivo inmutable de archivos de entrada y cálculo de SHA-256."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import shutil


@dataclass(frozen=True)
class ArchivedFile:
    original_path: Path
    archived_path: Path
    original_filename: str
    sha256: str
    size_bytes: int


def calculate_file_sha256(file_path: Path) -> str:
    """Calcula SHA-256 leyendo el archivo por bloques para no cargarlo entero."""
    digest = sha256()
    with Path(file_path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def archive_input_file(file_path: Path, archive_directory: Path) -> ArchivedFile:
    """Copia una entrada a un archivo histórico identificada por su hash.

    La copia conserva el contenido binario original. Si el mismo contenido ya
    está archivado con la misma extensión, no vuelve a copiarlo.
    """
    source = Path(file_path).resolve()
    destination_directory = Path(archive_directory).resolve()

    if not source.exists():
        raise FileNotFoundError(f"No se encontró el archivo de entrada: {source}")
    if not source.is_file():
        raise ValueError(f"La ruta de entrada no es un archivo: {source}")

    before = source.stat()
    file_hash = calculate_file_sha256(source)
    after = source.stat()
    if before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns:
        raise OSError("El archivo de entrada cambió mientras se calculaba su hash.")

    destination_directory.mkdir(parents=True, exist_ok=True)
    archived_path = destination_directory / f"{file_hash}{source.suffix.lower()}"
    if not archived_path.exists():
        shutil.copy2(source, archived_path)
        copied_hash = calculate_file_sha256(archived_path)
        if copied_hash != file_hash:
            archived_path.unlink(missing_ok=True)
            raise OSError("La copia archivada no coincide con el archivo original.")

    return ArchivedFile(
        original_path=source,
        archived_path=archived_path,
        original_filename=source.name,
        sha256=file_hash,
        size_bytes=after.st_size,
    )
