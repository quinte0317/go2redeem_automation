import sqlite3
import sys

from config import settings
from archive import archive_input_file
from database import (
    get_all_original_records,
    register_source_file,
    initialize_database,
    process_batch,
)
from exporter import export_records, export_rejected_records
from logging_config import configure_logger
from reader import EXPECTED_COLUMNS, read_records
from validator import validate_records


logger = configure_logger(settings.logs_directory)


def main() -> None:
    logger.info("========================================")
    logger.info("INICIO DE NUEVA EJECUCION")
    logger.info("Entorno: %s", settings.environment)
    logger.info("========================================")

    try:
        settings.output_directory.mkdir(parents=True, exist_ok=True)
        settings.archive_directory.mkdir(parents=True, exist_ok=True)
        settings.logs_directory.mkdir(parents=True, exist_ok=True)

        initialize_database(settings.database_file)

        # Conservamos una copia exacta del TXT antes de leerlo o procesarlo.
        archived_file = archive_input_file(
            settings.input_file,
            settings.archive_directory,
        )
        source_file_id, file_seen_before = register_source_file(
            database_path=settings.database_file,
            sha256_hash=archived_file.sha256,
            original_filename=archived_file.original_filename,
            archived_path=archived_file.archived_path,
            size_bytes=archived_file.size_bytes,
        )

        records = read_records(archived_file.archived_path)
        valid_records, rejected_records = validate_records(records)

        result = process_batch(
            database_path=settings.database_file,
            received=len(records),
            valid_records=valid_records,
            rejected_records=rejected_records,
            source_file_id=source_file_id,
        )

        all_original_records = get_all_original_records(
            settings.database_file
        )

        # El archivo principal contiene exclusivamente los datos originales.
        output_file = settings.output_directory / "registros_originales.csv"
        export_records(all_original_records, output_file, EXPECTED_COLUMNS)

        # Cada ejecución conserva su propio informe; no se sobrescribe el anterior.
        rejected_file = (
            settings.output_directory
            / f"registros_rechazados_ejecucion_{result.execution_id}.csv"
        )
        export_rejected_records(
            rejected_records,
            rejected_file,
            EXPECTED_COLUMNS,
        )

        logger.info("Archivo original: %s", archived_file.original_filename)
        logger.info("Archivo archivado: %s", archived_file.archived_path)
        logger.info("SHA-256 del archivo: %s", archived_file.sha256)
        logger.info("Archivo visto anteriormente: %s", file_seen_before)
        logger.info("Ejecución guardada con ID: %s", result.execution_id)
        logger.info("Registros recibidos: %s", len(records))
        logger.info("Registros válidos: %s", len(valid_records))
        logger.info("Registros rechazados: %s", len(rejected_records))
        logger.info("Registros originales nuevos: %s", len(result.new_records))
        logger.info("Registros omitidos por duplicidad exacta: %s", result.skipped)

        print("\n========== RESUMEN DE EJECUCION ==========")
        print(f"Entorno: {settings.environment}")
        print(f"ID de ejecución: {result.execution_id}")
        print(f"Archivo archivado: {archived_file.archived_path}")
        print(f"SHA-256: {archived_file.sha256}")
        print(f"Archivo visto anteriormente: {'Sí' if file_seen_before else 'No'}")
        print(f"Registros recibidos: {len(records)}")
        print(f"Registros válidos: {len(valid_records)}")
        print(f"Registros rechazados: {len(rejected_records)}")
        print(f"Registros originales nuevos: {len(result.new_records)}")
        print(f"Registros omitidos: {result.skipped}")
        print(f"Total histórico original: {len(all_original_records)}")
        print(f"Archivo principal: {output_file}")
        print(f"Informe de rechazados: {rejected_file}")
        print("==========================================\n")

        logger.info("Ejecución completada correctamente.")

    except (
        FileNotFoundError,
        ValueError,
        UnicodeDecodeError,
        OSError,
        sqlite3.Error,
    ) as error:
        logger.exception("Error durante la ejecución.")
        print(f"\nERROR: {error}")
        sys.exit(1)
    except Exception:
        logger.exception("Error inesperado durante la ejecución.")
        print("\nSe produjo un error inesperado. Consulta el archivo de logs.")
        sys.exit(1)


if __name__ == "__main__":
    main()
