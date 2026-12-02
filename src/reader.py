
import csv
from pathlib import Path


EXPECTED_COLUMNS = [
    "Tipo de Acción",
    "Estado usuario",
    "Nombre",
    "Apellido",
    "Email",
    "Número de Catalogo",
    "Número Documento",
    "Número Celular",
    "Dirección",
    "Ciudad",
    "País",
]


def read_records(file_path: Path) -> list[dict[str, str]]:

    if not file_path.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {file_path}"
        )

    records = []

    with open(
        file_path,
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("El archivo está vacío.")

        reader.fieldnames = [
            field.strip() for field in reader.fieldnames
        ]

        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(
                f"Las columnas no coinciden.\n"
                f"Esperadas: {EXPECTED_COLUMNS}\n"
                f"Recibidas: {reader.fieldnames}"
            )

        for line_number, row in enumerate(reader, start=2):

            if None in row:
                raise ValueError(
                    f"Hay columnas adicionales en la línea {line_number}"
                )

            if any(value is None for value in row.values()):
                raise ValueError(
                    f"Hay columnas incompletas en la línea {line_number}"
                )

            clean_record = {
                key: value.strip()
                for key, value in row.items()
            }

            records.append(clean_record)

    return records
