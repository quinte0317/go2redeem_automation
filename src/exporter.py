
import csv
from pathlib import Path


def export_records(
    records: list[dict[str, str]],
    output_path: Path,
    columns: list[str]
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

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


def export_rejected_records(
    rejected_records: list[dict],
    output_path: Path,
    columns: list[str]
) -> None:

    output_path.parent.mkdir(parents=True, exist_ok=True)

    report_columns = ["Linea", "Errores"] + columns

    with open(
        output_path,
        mode="w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=report_columns,
            extrasaction="raise"
        )

        writer.writeheader()

        for rejected in rejected_records:
            row = {
                "Linea": rejected["line"],
                "Errores": " | ".join(rejected["errors"])
            }

            row.update(rejected["record"])
            writer.writerow(row)
