"""Descarga controlada de archivos desde una acción explícita de la página."""

from dataclasses import dataclass
from pathlib import Path
import re
import uuid


@dataclass(frozen=True)
class DownloadResult:
    path: Path
    suggested_filename: str
    size_bytes: int


def _safe_filename(filename: str) -> str:
    """Reduce el nombre sugerido a un nombre local seguro, sin rutas."""
    name = Path(filename.replace("\\", "/")).name
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    if not name or name in {".", ".."}:
        raise ValueError("El navegador no proporcionó un nombre de archivo válido.")
    return name


def _available_path(directory: Path, filename: str) -> Path:
    candidate = directory / filename
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while True:
        candidate = directory / f"{stem}_{counter:03d}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def download_from_click(
    page,
    click_target,
    download_directory: Path,
    *,
    expected_extension: str = ".txt",
    timeout_ms: int = 60_000,
) -> DownloadResult:
    """Espera una descarga disparada por el clic de un locator de Playwright.

    ``click_target`` debe ser un Locator real obtenido al inspeccionar la
    interfaz autorizada. El módulo no inventa ni busca selectores por su cuenta.
    El archivo se guarda primero como temporal y se renombra al terminar.
    """
    extension = expected_extension.strip().lower()
    if not extension.startswith(".") or len(extension) < 2:
        raise ValueError("expected_extension debe tener formato, por ejemplo '.txt'.")
    if timeout_ms <= 0:
        raise ValueError("timeout_ms debe ser mayor que cero.")

    directory = Path(download_directory)
    directory.mkdir(parents=True, exist_ok=True)

    with page.expect_download(timeout=timeout_ms) as download_info:
        click_target.click()

    download = download_info.value
    suggested_filename = _safe_filename(download.suggested_filename)
    if Path(suggested_filename).suffix.lower() != extension:
        raise ValueError(
            f"Se esperaba un archivo {extension}, pero el navegador ofreció "
            f"'{suggested_filename}'."
        )

    destination = _available_path(directory, suggested_filename)
    temporary = directory / f".{destination.name}.{uuid.uuid4().hex}.part"

    try:
        download.save_as(str(temporary))
        if not temporary.is_file():
            raise OSError("Playwright no creó el archivo descargado.")
        size_bytes = temporary.stat().st_size
        if size_bytes <= 0:
            raise ValueError("El archivo descargado está vacío.")
        temporary.replace(destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return DownloadResult(
        path=destination,
        suggested_filename=suggested_filename,
        size_bytes=size_bytes,
    )
