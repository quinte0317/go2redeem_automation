import re


REQUIRED_FIELDS = [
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


def validate_email(email: str) -> bool:
    """Comprueba una estructura básica de correo electrónico."""
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return bool(re.fullmatch(pattern, email))


def validate_records(
    records: list[dict[str, str]],
) -> tuple[list[dict[str, str]], list[dict]]:
    """Valida registros y detecta duplicados dentro del mismo archivo.

    Una fila que ya es inválida no reserva su email/documento. Así, una fila
    defectuosa no provoca que otra fila válida posterior sea rechazada.
    """
    valid_records: list[dict[str, str]] = []
    rejected_records: list[dict] = []
    seen_emails: set[str] = set()
    seen_documents: set[str] = set()

    for line_number, record in enumerate(records, start=2):
        errors: list[str] = []

        for field in REQUIRED_FIELDS:
            value = record.get(field, "")
            if not isinstance(value, str) or not value.strip():
                errors.append(f"El campo '{field}' está vacío.")

        email = record.get("Email", "").strip().casefold()
        if email and not validate_email(email):
            errors.append("El formato del correo no es válido.")
        elif email and email in seen_emails:
            errors.append("El correo está duplicado dentro del archivo.")

        document = record.get("Número Documento", "").strip().casefold()
        if document and document in seen_documents:
            errors.append("El documento está duplicado dentro del archivo.")

        if errors:
            rejected_records.append({
                "line": line_number,
                "record": record.copy(),
                "errors": errors,
            })
            continue

        valid_records.append(record.copy())
        if email:
            seen_emails.add(email)
        if document:
            seen_documents.add(document)

    return valid_records, rejected_records
