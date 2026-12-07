"""Load and score the bundled rainfall and water-level dataset."""

from __future__ import annotations

import csv
import io
import math
from pathlib import Path
from typing import Any

from fuzzy_sugeno import infer_sugeno


REQUIRED_COLUMNS = ("tanggal", "curah_hujan", "ketinggian_air")


def load_flood_dataset(path: Path) -> list[dict[str, str]]:
    """Read the bundled CSV and validate required fields and numeric inputs."""
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        headers = reader.fieldnames or []
        missing = [column for column in REQUIRED_COLUMNS if column not in headers]
        if missing:
            raise ValueError("Kolom wajib tidak ditemukan: " + ", ".join(missing))

        rows = []
        for row in reader:
            line_number = reader.line_num
            for column in ("curah_hujan", "ketinggian_air"):
                value_text = row.get(column)
                try:
                    value = float(value_text) if value_text is not None else math.nan
                except ValueError as error:
                    raise ValueError(
                        f"Nilai {column} pada baris {line_number} bukan angka."
                    ) from error
                if not math.isfinite(value):
                    raise ValueError(
                        f"Nilai {column} pada baris {line_number} bukan angka valid."
                    )
            rows.append(row)

    if not rows:
        raise ValueError("Dataset tidak memiliki baris data.")
    return rows


def score_flood_dataset(
    rows: list[dict[str, str]],
    rainfall_max: float = 300.0,
    water_level_max: float = 300.0,
) -> list[dict[str, Any]]:
    """Add Sugeno scores and risk zones while preserving original columns."""
    scored_rows = []
    for row_number, row in enumerate(rows, start=2):
        try:
            result = infer_sugeno(
                float(row["curah_hujan"]),
                float(row["ketinggian_air"]),
                rainfall_max,
                water_level_max,
            )
        except (KeyError, TypeError, ValueError, ArithmeticError) as error:
            raise ValueError(f"Data pada baris {row_number} tidak valid: {error}") from error
        scored_rows.append(
            {
                **row,
                "Skor risiko Sugeno": round(result["skor"], 2),
                "Zona risiko": result["zona"],
            }
        )
    return scored_rows


def serialize_scored_dataset(rows: list[dict[str, Any]]) -> bytes:
    """Serialize scored rows to a UTF-8 CSV download."""
    if not rows:
        raise ValueError("Tidak ada hasil untuk disimpan.")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode("utf-8-sig")
