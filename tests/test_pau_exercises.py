"""Checks for the PAU-based blocks (pau_p.json = problemas, pau_q.json = cuestiones) of 1.º and 2.º."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from app import app as flask_app, load_exercise_catalogue
from services.exercise_attempt_service import GRADE_CORRECT, start_or_resume_attempt, submit_attempt

ROOT = Path(__file__).resolve().parents[1]
PAU_KINDS = {"adapted_from_pau", "official_pau"}
BLOCKS = {"pau_p": "Problemas PAU", "pau_q": "Cuestiones PAU"}


def pau_exercises() -> list[dict]:
    return [e for e in load_exercise_catalogue()["exercises"] if e["origin"]["kind"] in PAU_KINDS]


def test_pau_exercises_exist_and_cite_their_exam():
    exercises = pau_exercises()
    assert exercises
    for exercise in exercises:
        assert exercise["family"] in BLOCKS, exercise["id"]
        assert exercise["block"] == BLOCKS[exercise["family"]], exercise["id"]
        assert exercise["id"].startswith(f"{exercise['topic']}_{exercise['family']}_"), exercise["id"]
        assert exercise["origin"]["reference"].startswith("PAU Catalunya"), exercise["id"]
        assert exercise["origin"]["adaptation_note"], exercise["id"]


def test_pau_statements_parts_match_fields():
    for exercise in pau_exercises():
        statement = exercise["statement_source"]
        assert "<" not in statement and "$" not in statement, exercise["id"]
        parts = [line[1] for line in statement.splitlines() if line[:1] == "(" and line[2:3] == ")"]
        assert parts == [chr(ord("a") + i) for i in range(len(parts))], exercise["id"]
        assert len(parts) == exercise["parts_count"], exercise["id"]
        assert set(parts) == {field["part"] for field in exercise["response_fields"]}, exercise["id"]


def test_pau_assets_are_valid_svg():
    for exercise in pau_exercises():
        assert len(exercise["assets"]) <= 1, exercise["id"]
        for asset in exercise["assets"]:
            assert asset["alt"], exercise["id"]
            root = ET.fromstring((ROOT / asset["path"]).read_text(encoding="utf-8"))
            assert root.attrib["viewBox"] == "0 0 640 360", exercise["id"]
            assert "max-width:100%;height:auto" in root.attrib["style"], exercise["id"]


def test_pau_expected_answers_grade_as_correct():
    def as_text(value):
        return str(value).replace(".", ",")

    with flask_app.app_context():
        for exercise in pau_exercises():
            values = {}
            for field in exercise["response_fields"]:
                if field["type"] == "numeric":
                    values[field["id"]] = as_text(field["expected_value"])
                elif field["type"] == "single_choice":
                    values[field["id"]] = field["correct_option_id"]
                elif field["type"] == "function":
                    values[field["id"]] = field["canonical_expression"]
            attempt, _ = start_or_resume_attempt("Guest", exercise)
            submit_attempt("Guest", attempt.id, exercise, values)
            wrong = [r.field_id for r in attempt.responses if r.grading_status != GRADE_CORRECT]
            assert not wrong, (exercise["id"], wrong)
