"""origin.exam: the exam of each PAU exercise in separate fields."""
from __future__ import annotations

import pytest

from app import load_exercise_catalogue
from scripts.validate_exercises import ValidationResult, validate_lightweight_origin
from services.pau_exam import PAU_KINDS, parse_exam_reference


def exam(year, sitting, series, exercise, option=None, part=None, special=False):
    return {
        "region": "catalunya", "year": year, "sitting": sitting, "special": special,
        "series": series, "exercise": exercise, "option": option, "part": part,
    }


@pytest.mark.parametrize("reference, expected", [
    ("juny 2025, sèrie 1, exercici 1", exam(2025, "juny", 1, "E1")),
    ("setembre 2001, sèrie 4, problema P2 (opció A)", exam(2001, "setembre", 4, "P2", "A")),
    ("juny 2009, sèrie 3, qüestió Q3.2 (opció B)", exam(2009, "juny", 3, "Q3.2", "B")),
    ("juny 2026 (tribunal especial), sèrie 5, exercici 1 (opció B)", exam(2026, "juny", 5, "E1", "B", special=True)),
    ("juny 2024, sèrie 1, problema P6, apartat b", exam(2024, "juny", 1, "P6", part="b")),
    ("juny 2024, sèrie 1, problema P6 (apartat a)", exam(2024, "juny", 1, "P6", part="a")),
])
def test_references_are_parsed(reference, expected):
    assert parse_exam_reference(f"PAU Catalunya, Física, {reference}") == expected


@pytest.mark.parametrize("reference", [
    "",
    "PAU Catalunya, Física, juny 2025 (tribunal especial), exercici 2",  # no series
    "PAU Catalunya, Física, juny 2025, sèrie 1, exercici 1 i més",
])
def test_unknown_references_are_not_guessed(reference):
    assert parse_exam_reference(reference) is None


def test_every_pau_exercise_has_its_exam_fields():
    exercises = [e for e in load_exercise_catalogue()["exercises"] if e["origin"]["kind"] in PAU_KINDS]
    assert exercises
    for exercise in exercises:
        origin = exercise["origin"]
        assert origin["exam"] == parse_exam_reference(origin["reference"]), exercise["id"]


def test_validator_rejects_exam_fields_that_do_not_match_the_reference():
    origin = {
        "kind": "adapted_from_pau",
        "reference": "PAU Catalunya, Física, juny 2025, sèrie 1, exercici 1",
        "exam": exam(2024, "juny", 1, "E1"),
        "source": "test",
    }
    result = ValidationResult()
    validate_lightweight_origin({"origin": origin}, "x", result)
    assert len(result.errors) == 1 and "origin.exam" in result.errors[0]
    origin["exam"]["year"] = 2025
    result = ValidationResult()
    validate_lightweight_origin({"origin": origin}, "x", result)
    assert result.errors == []
