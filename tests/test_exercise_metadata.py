from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

from app import exercise_filter_options, load_exercise_catalogue


ROOT = Path(__file__).resolve().parents[1]


def load_script(relative_path: str, module_name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, ROOT / relative_path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_exercise_metadata_validation_allows_planned_missing_files():
    validate_exercises = load_script("scripts/validate_exercises.py", "validate_exercises")

    result = validate_exercises.validate_all(ROOT)

    assert not result.errors
    assert result.topic_file_count >= 1
    assert result.exercise_count >= 4
    assert result.warnings


def test_build_exercise_index_preview_contains_practice_fields():
    build_exercise_index = load_script("scripts/build_exercise_index.py", "build_exercise_index")

    index = build_exercise_index.build_index(ROOT, write=False)

    assert index["version"] == 1
    assert index["generated"] is True
    assert len(index["exercises"]) >= 4

    expected_ids = {
        "faraday_area_motional_001",
        "faraday_b_variable_001",
        "faraday_theta_rotation_001",
        "faraday_period_ratio_001",
    }
    assert expected_ids.issubset({exercise["id"] for exercise in index["exercises"]})

    required_fields = {
        "id",
        "version",
        "title",
        "course",
        "block",
        "topic",
        "concept",
        "exercise_type",
        "subtype",
        "difficulty",
        "estimated_time_min",
        "statement_pdf",
        "solution_pdf",
        "tags",
        "workflow",
    }
    for exercise in index["exercises"]:
        assert required_fields.issubset(exercise)
        if exercise["id"] in expected_ids:
            assert exercise["workflow"]["status"] == "planned"


def test_exercise_catalogue_loads_t0_t1_and_t2_as_separate_banks():
    exercises = load_exercise_catalogue()["exercises"]

    assert exercises
    for exercise in exercises:
        expected_course = "1bach" if int(exercise["topic"][1:]) <= 6 else "2bach"
        assert exercise["course"] == expected_course, exercise["id"]
    assert "faraday_area_motional_001" not in {exercise["id"] for exercise in exercises}
    topics = {exercise["topic"] for exercise in exercises}
    assert {"t0", "t1", "t2"}.issubset(topics)
    for topic in ("t0", "t1", "t2"):
        topic_exercises = [exercise for exercise in exercises if exercise["topic"] == topic]
        assert topic_exercises
        assert all(exercise["id"].startswith(f"{topic}_") for exercise in topic_exercises)


def test_exercise_type_filter_follows_topic_and_lesson_order():
    exercises = load_exercise_catalogue()["exercises"]

    grouped_types = exercise_filter_options(exercises)["types"]
    flattened = [
        (topic_title, type_key)
        for topic_title, topic_types in grouped_types
        for type_key, _ in topic_types
    ]

    t0_keys = [type_key for topic_title, type_key in flattened if topic_title.startswith("T0 ·")]
    assert t0_keys == [
        "1bach:t0:units",
        "1bach:t0:vectors",
        "1bach:t0:measurement",
        "1bach:t0:calculus_graphs",
    ]
    first_t1 = next(index for index, (_, type_key) in enumerate(flattened) if ":t1:" in type_key)
    assert all(":t0:" in type_key for _, type_key in flattened[:first_t1])


def test_first_year_exercises_have_uniform_origin():
    validate_exercises = load_script("scripts/validate_exercises.py", "validate_exercises")
    catalogue = [
        exercise
        for path in sorted((ROOT / "content/exercises/1bach").glob("t*/*.json"))
        if path.name != "_topic.json"
        for exercise in json.loads(path.read_text(encoding="utf-8"))["exercises"]
    ]

    assert len(catalogue) >= 480
    for exercise in catalogue:
        origin = exercise["origin"]
        assert origin["kind"] in validate_exercises.ORIGIN_KINDS, exercise["id"]
        assert "reference" in origin, exercise["id"]
        assert origin["source"], exercise["id"]


def test_origin_validation_rejects_missing_reference_and_unknown_kind():
    validate_exercises = load_script("scripts/validate_exercises.py", "validate_exercises")
    result = validate_exercises.ValidationResult()

    validate_exercises.validate_lightweight_origin(
        {"origin": {"kind": "t0_bank_v5_extension", "source": "x"}}, "x_001", result
    )
    assert any("origin.kind" in error for error in result.errors)
    assert any("origin.reference" in error for error in result.errors)

    result = validate_exercises.ValidationResult()
    validate_exercises.validate_lightweight_origin(
        {"origin": {"kind": "adapted_from_pau", "reference": None, "source": "x"}}, "x_002", result
    )
    assert any("required for adapted_from_pau" in error for error in result.errors)
