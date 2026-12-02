
import logging
import sys
import tempfile
import unittest

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIRECTORY = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_DIRECTORY))

from integrations.mock_client import MockIntegrationClient


def create_test_record():
    return {
        "Tipo de Acción": "1",
        "Estado usuario": "2",
        "Nombre": "Usuario",
        "Apellido": "Prueba",
        "Email": "equinteromrw01@example.com",
        "Número de Catalogo": "045",
        "Número Documento": "TEST-DOC-000001",
        "Número Celular": "0000000000",
        "Dirección": "Calle Ficticia 123",
        "Ciudad": "Bogota",
        "País": "CO"
    }


class TestMockIntegration(unittest.TestCase):

    def setUp(self):
        self.logger = logging.getLogger("test_integration")
        self.client = MockIntegrationClient(self.logger)

        self.columns = list(create_test_record().keys())

    def test_simulate_submission(self):

        with tempfile.TemporaryDirectory() as temporary_directory:

            output_path = (
                Path(temporary_directory) /
                "integration_preview.csv"
            )

            records = [create_test_record()]

            result = self.client.simulate_submission(
                records,
                output_path,
                self.columns
            )

            self.assertEqual(result, 1)
            self.assertTrue(output_path.exists())

    def test_reject_non_test_email(self):

        with tempfile.TemporaryDirectory() as temporary_directory:

            output_path = (
                Path(temporary_directory) /
                "integration_preview.csv"
            )

            record = create_test_record()
            record["Email"] = "usuario@gmail.com"

            with self.assertRaises(ValueError):

                self.client.simulate_submission(
                    [record],
                    output_path,
                    self.columns
                )

    def test_reject_non_test_document(self):

        with tempfile.TemporaryDirectory() as temporary_directory:

            output_path = (
                Path(temporary_directory) /
                "integration_preview.csv"
            )

            record = create_test_record()
            record["Número Documento"] = "123456789"

            with self.assertRaises(ValueError):

                self.client.simulate_submission(
                    [record],
                    output_path,
                    self.columns
                )


if __name__ == "__main__":
    unittest.main()
