"""Inference helpers for the flood-risk Sugeno prototype."""

from __future__ import annotations

from math import isfinite
from typing import Any


TERMS = ("Rendah", "Sedang", "Tinggi")

RULE_OUTPUTS = {
    ("Rendah", "Rendah"): 10.0,
    ("Rendah", "Sedang"): 30.0,
    ("Rendah", "Tinggi"): 55.0,
    ("Sedang", "Rendah"): 30.0,
    ("Sedang", "Sedang"): 55.0,
    ("Sedang", "Tinggi"): 80.0,
    ("Tinggi", "Rendah"): 55.0,
    ("Tinggi", "Sedang"): 80.0,
    ("Tinggi", "Tinggi"): 95.0,
}


def _left_shoulder(value: float, plateau_end: float, zero_at: float) -> float:
    if value <= plateau_end:
        return 1.0
    if value >= zero_at:
        return 0.0
    return (zero_at - value) / (zero_at - plateau_end)


def _triangle(value: float, left: float, peak: float, right: float) -> float:
    if value <= left or value >= right:
        return 0.0
    if value == peak:
        return 1.0
    if value < peak:
        return (value - left) / (peak - left)
    return (right - value) / (right - peak)


def _right_shoulder(value: float, zero_at: float, plateau_start: float) -> float:
    if value <= zero_at:
        return 0.0
    if value >= plateau_start:
        return 1.0
    return (value - zero_at) / (plateau_start - zero_at)


def memberships(value: float, maximum: float) -> dict[str, float]:
    """Return low/medium/high membership degrees on a configurable scale."""
    if not isfinite(value) or not isfinite(maximum) or maximum <= 0:
        raise ValueError("Nilai dan batas maksimum harus berupa angka yang valid.")
    if value < 0 or value > maximum:
        raise ValueError(f"Nilai harus berada di antara 0 dan {maximum:g}.")

    return {
        "Rendah": _left_shoulder(value, maximum * 0.2, maximum * 0.5),
        "Sedang": _triangle(
            value, maximum * 0.2, maximum * 0.5, maximum * 0.8
        ),
        "Tinggi": _right_shoulder(value, maximum * 0.5, maximum * 0.8),
    }


def classify_risk(score: float) -> str:
    if score < 35:
        return "Rendah"
    if score < 65:
        return "Sedang"
    return "Tinggi"


def infer_sugeno(
    rainfall: float,
    water_level: float,
    rainfall_max: float = 300.0,
    water_level_max: float = 300.0,
) -> dict[str, Any]:
    """Calculate a zero-order Sugeno score using product rule firing strengths."""
    rain_membership = memberships(rainfall, rainfall_max)
    water_membership = memberships(water_level, water_level_max)

    rules = []
    weighted_sum = 0.0
    strength_sum = 0.0
    for (rain_term, water_term), output in RULE_OUTPUTS.items():
        strength = rain_membership[rain_term] * water_membership[water_term]
        weighted_sum += strength * output
        strength_sum += strength
        rules.append(
            {
                "curah_hujan": rain_term,
                "ketinggian_air": water_term,
                "kekuatan": strength,
                "konsekuen": output,
            }
        )

    if strength_sum == 0:
        raise ArithmeticError("Tidak ada aturan fuzzy yang aktif untuk input ini.")

    score = weighted_sum / strength_sum
    return {
        "skor": score,
        "zona": classify_risk(score),
        "keanggotaan_curah_hujan": rain_membership,
        "keanggotaan_ketinggian_air": water_membership,
        "aturan": rules,
    }
