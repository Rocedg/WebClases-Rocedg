"""Structured exam data (`origin.exam`) of the PAU exercises.

`origin.reference` stays the text people read and the only one written by hand.
`origin.exam` holds the same information in separate fields, so exercises can be
filtered, sorted and grouped by exam. scripts/add_pau_exam_fields.py fills it in
and scripts/validate_exercises.py checks that both agree.
"""

from __future__ import annotations

import re
from typing import Any

PAU_KINDS = {"adapted_from_pau", "official_pau"}

# "PAU Catalunya, Física, juny 2025 (tribunal especial), sèrie 4, exercici 1 (opció A)"
# "PAU Catalunya, Física, juny 2024, sèrie 1, problema P6, apartat b"
REFERENCE_PATTERN = re.compile(
    r"PAU Catalunya, Física, (?P<sitting>juny|setembre) (?P<year>\d{4})"
    r"(?P<special> \(tribunal especial\))?"
    r", sèrie (?P<series>\d+)"
    r", (?:exercici (?P<number>\d+)|problema (?P<problem>P\d+)|qüestió (?P<question>Q\d+(?:\.\d+)?))"
    r"(?: \(opció (?P<option>[AB])\))?"
    r"(?:, apartat (?P<part>[a-z])| \(apartat (?P<part_in_brackets>[a-z])\))?"
)


def parse_exam_reference(reference: str) -> dict[str, Any] | None:
    """Return the exam fields of a PAU reference, or None if it is not understood."""
    match = REFERENCE_PATTERN.fullmatch(reference)
    if match is None:
        return None
    return {
        "region": "catalunya",
        "year": int(match["year"]),
        "sitting": match["sitting"],
        "special": match["special"] is not None,
        "series": int(match["series"]),
        "exercise": match["problem"] or match["question"] or f"E{match['number']}",
        "option": match["option"],
        "part": match["part"] or match["part_in_brackets"],
    }


SITTING_NAMES = {"juny": "junio", "setembre": "septiembre"}


def pau_label(exercise: dict[str, Any]) -> str | None:
    """Short text of the exam an exercise comes from: "PAU junio 2026, serie 1"."""
    exam = (exercise.get("origin") or {}).get("exam")
    if not exam:
        return None
    return f"PAU {SITTING_NAMES[exam['sitting']]} {exam['year']}, serie {exam['series']}"
