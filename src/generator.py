
def generate_test_records(
    records: list[dict[str, str]],
    start_number: int = 1
) -> list[dict[str, str]]:

    if start_number < 1:
        raise ValueError(
            "El número inicial debe ser mayor que cero."
        )

    generated_records = []

    for index, record in enumerate(records):

        sequence = start_number + index

        # Creamos una copia para proteger los datos originales
        generated_record = record.copy()

        # Generamos un correo de prueba incremental
        generated_email = (
            f"equinteromrw{sequence:02d}@example.com"
        )

        # Generamos un identificador exclusivamente de prueba
        generated_document = (
            f"TEST-DOC-{sequence:06d}"
        )

        generated_record["Email"] = generated_email

        generated_record["Número Documento"] = (
            generated_document
        )

        generated_records.append(generated_record)

    return generated_records
