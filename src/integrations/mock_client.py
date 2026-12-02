
import csv
import logging

from pathlib import Path


class MockIntegrationClient:
    """
    Simulador local de integración.

    No realiza conexiones de red ni envía datos a Go2Redeem.
    Solo prepara un archivo de prueba con registros sintéticos.
    """

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def simulate_submission(
        self,
        records: list[dict[str, str]],
        output_path: Path,
        columns: list[str]
    ) -> int:

        # Verificamos que solo se utilicen registros de prueba.
        for index, record in enumerate(records, start=1):

            email = record.get("Email", "")
            document = record.get("Número Documento", "")

            if not email.endswith("@example.com"):
                raise ValueError(
                    f"El registro {index} no tiene un email de prueba."
                )

            if not document.startswith("TEST-DOC-"):
                raise ValueError(
                    f"El registro {index} no tiene un documento de prueba."
                )

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        # Preparamos una vista previa local, sin enviar información.
        with open(
            output_path,
            mode="w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=columns,
                extrasaction="raise"
            )

            writer.writeheader()
            writer.writerows(records)

        simulated_count = len(records)

        self.logger.info(
            "SIMULACION: %s registros preparados localmente.",
            simulated_count
        )

        self.logger.info(
            "SIMULACION: no se ha realizado ninguna conexión externa."
        )

        return simulated_count
