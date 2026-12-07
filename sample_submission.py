"""Read and validate a Kaggle sample submission CSV."""

from __future__ import annotations

import csv
import io
import math
from pathlib import Path
from typing import Any


def find_sample_submission(project_dir: Path) -> Path | None:
    candidates = (
        project_dir / "sample_submission.csv",
        project_dir / "sample_submission.csv" / "sample_submission.csv",
    )
    return next((path for path in candidates if path.is_file()), None)


def load_sample_submission(path: Path) -> dict[str, Any]:
    contents = path.read_bytes()
    reader = csv.DictReader(io.StringIO(contents.decode("utf-8-sig")))
    headers = reader.fieldnames or []
    missing = {"id", "FloodProbability"}.difference(headers)
    if missing:
        raise ValueError(
            "Kolom wajib tidak ditemukan: " + ", ".join(sorted(missing))
        )

    count = 0
    total = 0.0
    minimum = math.inf
    maximum = -math.inf
    preview = []
    for row in reader:
        value_text = row.get("FloodProbability")
        try:
            value = float(value_text) if value_text is not None else math.nan
        except ValueError as error:
            raise ValueError(
                f"FloodProbability pada baris {reader.line_num} bukan angka."
            ) from error
        if not math.isfinite(value):
            raise ValueError(
                f"FloodProbability pada baris {reader.line_num} bukan angka valid."
            )
        count += 1
        total += value
        minimum = min(minimum, value)
        maximum = max(maximum, value)
        if count <= 10:
            preview.append(row)

    if count == 0:
        raise ValueError("File sample submission tidak memiliki baris data.")

    return {
        "contents": contents,
        "row_count": count,
        "mean": total / count,
        "minimum": minimum,
        "maximum": maximum,
        "preview": preview,
    }
